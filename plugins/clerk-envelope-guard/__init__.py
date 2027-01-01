"""Ensure clerk replies conform to the required JSON envelope and rest on tool results.

An ``ok`` reply passes only when the tool calls of the same turn back it. A claimed change needs a write tool that
succeeded, and every id in the reply must appear in the request, the conversation or a tool call. Without a write,
an outcome that states a finished one ("one task was created") is withheld, ``readback`` becomes null, and any other
outcome that uses a word such as "created" says that no write succeeded. Text copied from a tool result is no claim.
"""

from __future__ import annotations

from collections import OrderedDict
import json
import logging
import re
import threading
from typing import Any

logger = logging.getLogger(__name__)

_REQUIRED_KEYS = frozenset({"status", "outcome", "ids", "items", "readback", "error"})
_STATUSES = frozenset({"ok", "refused", "error", "unavailable"})
_FENCED_JSON = re.compile(r"```json[ \t]*\r?\n(.*?)\r?\n```", re.DOTALL)
_NEWLINES = re.compile(r"(?:\r\n|\r|\n)+")
_TRACKER_TOOL = re.compile(r"^(?:mcp__|youtrack_)")
_READ_TOOL = re.compile(r"(?:^|_)(?:list|read|get|search|find|syntax|page|preview)(?:_|$)")
_FAILED_RESULT = re.compile(r'\\*"ok\\*":\s*false')
_WRITE_WORD = (
    r"(?:added|assigned|attached|changed|closed|commented|created|deleted|filed|linked|logged|marked|moved|posted|"
    r"recorded|removed|reopened|updated)"
)
_CLAIMS_WRITE = re.compile(rf"\b(?:applied|{_WRITE_WORD})\b", re.IGNORECASE)
# "One task was created" and "Added a comment" state a finished write; "created 2026-12-07" describes a record.
_FINISHED_WRITE = re.compile(
    rf"\b(?:was|were|been)\s+{_WRITE_WORD}\b"
    r"(?!\s+(?:since|between|before|after|within|in\s+the\s+(?:last|past)|(?:on\s+)?\d{4}-))"
    rf"|^\W*(?:(?:so|and|then|i)\s+)*{_WRITE_WORD}\s+(?:an?|the|one|new|task|ticket|issue|comment|label|"
    r"\d+(?![-\d])|[a-z]+-\d+)\b",
    re.IGNORECASE,
)
_NOT_A_CLAIM = re.compile(
    r"\b(?:no|not|nothing|none|never|without|already|if|whether|that|which|must|cannot)\b|n't", re.IGNORECASE
)
_CLAUSE_END = re.compile(r"[.;:,]\s|\n| but ")
_CLAIMS_LOOKUP = re.compile(r"\b(?:found|list(?:ed)?|match(?:es|ed|ing)?|none|read|returned|returns)\b", re.IGNORECASE)
_NO_WRITE_NOTE = " (Checked: no write succeeded in this run.)"
_ID_KEY = re.compile(r"(?:^|_)(?:id|number)$")
_MAX_TURNS = 256


class _Turn:
    """What one agent turn received, called and got back."""

    def __init__(self) -> None:
        self.seen: list[str] = []
        self.results: list[str] = []
        self.has_history = False
        self.called = False
        self.wrote = False


_turns: OrderedDict[tuple[str, str], _Turn] = OrderedDict()
_turns_lock = threading.Lock()


def _turn(session_id: str, turn_id: str) -> _Turn:
    with _turns_lock:
        turn = _turns.setdefault((session_id, turn_id), _Turn())
        _turns.move_to_end((session_id, turn_id))
        while len(_turns) > _MAX_TURNS:
            _turns.popitem(last=False)
        return turn


def _text(value: Any) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)


def _on_pre_llm_call(
    session_id: str = "", turn_id: str = "", user_message: Any = "", conversation_history: Any = None,
    is_first_turn: bool = True, **_: Any,
) -> None:
    turn = _turn(session_id, turn_id)
    turn.has_history = not is_first_turn
    turn.seen += [_text(user_message), _text(conversation_history or [])]


def _on_post_tool_call(
    tool_name: str = "", args: Any = None, result: Any = None, status: str = "", session_id: str = "",
    turn_id: str = "", **_: Any,
) -> None:
    """Record the call. Only a tracker tool that succeeded can back a reply."""
    turn = _turn(session_id, turn_id)
    text = _text(result)
    turn.seen.append(text)
    if status != "ok" or _FAILED_RESULT.search(text) or not _TRACKER_TOOL.search(tool_name):
        return
    turn.called = True
    turn.results.append(_words(text))
    turn.seen.append(_text(args))
    # A dispatcher tool such as do_action names the real operation in its arguments.
    action = args.get("action") if isinstance(args, dict) else None
    if not _READ_TOOL.search(action if isinstance(action, str) else tool_name):
        turn.wrote = True


def _named_ids(value: Any, key: str = "") -> list[str]:
    """Every id or number a readback states, at any depth."""
    if isinstance(value, dict):
        return [found for name, item in value.items() for found in _named_ids(item, str(name))]
    if isinstance(value, list):
        return [found for item in value for found in _named_ids(item, key)]
    if _ID_KEY.search(key) and isinstance(value, (int, str)) and not isinstance(value, bool) and value != "":
        return [str(value)]
    return []


def _words(text: str) -> str:
    """Only the words: a tool result escapes the line breaks and quotes that a reply shows plainly."""
    plain = re.sub(r"\\+[nrt]", " ", text)
    return " " + re.sub(r"\W+", " ", plain).strip() + " "


def _own_clauses(outcome: str, turn: _Turn) -> list[str]:
    """The clauses the agent wrote itself. Two neighbours that a tool result holds in a row are the record's text."""
    clauses = [clause for clause in _CLAUSE_END.split(outcome) if clause.strip()]
    copied: set[int] = set()
    for i, pair in enumerate(zip(clauses, clauses[1:])):
        if any(_words(" ".join(pair)) in result for result in turn.results):
            copied |= {i, i + 1}
    return [clause for i, clause in enumerate(clauses) if i not in copied]


def _states_finished_write(clauses: list[str]) -> bool:
    return any(_FINISHED_WRITE.search(clause) and not _NOT_A_CLAIM.search(clause) for clause in clauses)


def _unbacked(envelope: dict[str, Any], turn: _Turn) -> str | None:
    """Say why the turn's tool calls do not support an ``ok`` reply, or return None."""
    if envelope["status"] != "ok":
        return None
    clauses = _own_clauses(envelope["outcome"], turn)
    claims_write = envelope["readback"] and any(_CLAIMS_WRITE.search(clause) for clause in clauses)
    if not turn.wrote and (claims_write or _states_finished_write(clauses)):
        return "The reply reports a write, but no write tool succeeded in this run. Nothing was changed."
    states_result = envelope["ids"] or envelope["items"] or _CLAIMS_LOOKUP.search(envelope["outcome"])
    if states_result and not turn.called and not turn.has_history:
        return "The reply reports a result, but no tool answered in this run."
    seen = "\n".join(turn.seen)
    for record_id in [str(i) for i in envelope["ids"]] + _named_ids(envelope["readback"]):
        if not re.search(rf"(?<!\w){re.escape(record_id)}(?!\w)", seen):
            changed = " A write tool did run: read the record before you try again." if turn.wrote else ""
            return f"The reply names id {record_id[:40]}, which no tool returned in this run.{changed}"
    return None


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON constant: {value}")


def _valid_envelope(value: Any) -> bool:
    if not isinstance(value, dict) or set(value) != _REQUIRED_KEYS:
        return False
    if not isinstance(value["status"], str) or value["status"] not in _STATUSES:
        return False
    if not isinstance(value["outcome"], str):
        return False
    if not isinstance(value["ids"], list) or not isinstance(value["items"], list):
        return False

    error = value["error"]
    if value["status"] == "ok":
        return error is None
    return (
        isinstance(error, dict)
        and isinstance(error.get("code"), str)
        and isinstance(error.get("message"), str)
    )


def _parse_envelope(candidate: str) -> dict[str, Any] | None:
    try:
        envelope = json.loads(candidate, parse_constant=_reject_json_constant)
    except (json.JSONDecodeError, ValueError):
        return None
    return envelope if _valid_envelope(envelope) else None


def _why_invalid(candidate: str) -> str:
    """Say where a reply that starts as JSON breaks; prose gets no reason."""
    if not candidate.startswith("{"):
        return ""
    try:
        json.loads(candidate, parse_constant=_reject_json_constant)
    except json.JSONDecodeError as exc:
        near = candidate[max(0, exc.pos - 40):exc.pos + 20]
        return f" [{exc.msg} at character {exc.pos} of {len(candidate)}, near {near!r}]"
    except ValueError as exc:
        return f" [{exc}]"
    return " [valid JSON, but its keys or types are not those of the envelope]"


def _error_reply(code: str, outcome: str, message: str) -> str:
    return json.dumps(
        {
            "status": "error",
            "outcome": outcome,
            "ids": [],
            "items": [],
            "readback": None,
            "error": {"code": code, "message": message},
        },
        separators=(",", ":"),
    )


def _on_transform_llm_output(
    response_text: Any = "", session_id: str = "", turn_id: str = "", **_: Any
) -> str | None:
    """Pass a valid, backed envelope, salvage one from the last line, or return an error envelope."""
    if not isinstance(response_text, str) or not response_text.strip():
        return None

    original_text = response_text
    candidate = original_text.strip()

    fenced = _FENCED_JSON.fullmatch(candidate)
    if fenced is not None:
        candidate = fenced.group(1).strip()

    last_non_empty_line = next(
        (line.strip() for line in reversed(original_text.splitlines()) if line.strip()),
        "",
    )
    envelope = _parse_envelope(candidate)
    salvaged = None
    if envelope is None:
        envelope = _parse_envelope(last_non_empty_line)
        salvaged = last_non_empty_line
    if envelope is None:
        message = _NEWLINES.sub(" ", original_text)[:200] + _why_invalid(candidate)
        return _error_reply("agent_stopped", "agent stopped before giving a valid reply", message)

    turn = _turn(session_id, turn_id)
    reason = _unbacked(envelope, turn)
    if reason:
        logger.warning("clerk reply withheld in session %s: %s", session_id, reason)
        return _error_reply("unbacked_reply", "the reply was withheld because no tool result backs it", reason)
    if envelope["status"] == "ok" and not turn.wrote:
        claims_write = _CLAIMS_WRITE.search(envelope["outcome"])
        if claims_write or envelope["readback"]:
            outcome = envelope["outcome"] + (_NO_WRITE_NOTE if claims_write else "")
            return json.dumps(
                {**envelope, "outcome": outcome, "readback": None}, ensure_ascii=False, separators=(",", ":")
            )
    return salvaged


def register(ctx: Any) -> None:
    ctx.register_hook("pre_llm_call", _on_pre_llm_call)
    ctx.register_hook("post_tool_call", _on_post_tool_call)
    # hold_stream keeps an unchecked reply from reaching the caller, also when the check itself fails.
    ctx.register_hook("transform_llm_output", _on_transform_llm_output, hold_stream=True)
