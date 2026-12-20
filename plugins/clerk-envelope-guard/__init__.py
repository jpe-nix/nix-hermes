"""Ensure clerk replies conform to the required JSON envelope."""

from __future__ import annotations

import json
import re
from typing import Any

_REQUIRED_KEYS = frozenset({"status", "outcome", "ids", "items", "readback", "error"})
_STATUSES = frozenset({"ok", "refused", "error", "unavailable"})
_FENCED_JSON = re.compile(r"```json[ \t]*\r?\n(.*?)\r?\n```", re.DOTALL)
_NEWLINES = re.compile(r"(?:\r\n|\r|\n)+")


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


def _is_valid_envelope_text(candidate: str) -> bool:
    try:
        envelope = json.loads(candidate, parse_constant=_reject_json_constant)
    except (json.JSONDecodeError, ValueError):
        return False
    return _valid_envelope(envelope)


def _error_reply(original_text: str) -> str:
    message = _NEWLINES.sub(" ", original_text)[:200]
    return json.dumps(
        {
            "status": "error",
            "outcome": "agent stopped before giving a valid reply",
            "ids": [],
            "items": [],
            "readback": None,
            "error": {"code": "agent_stopped", "message": message},
        },
        separators=(",", ":"),
    )


def _on_transform_llm_output(response_text: Any = "", **_: Any) -> str | None:
    """Leave valid envelopes alone, salvage a final envelope, or wrap errors."""
    if not isinstance(response_text, str) or not response_text.strip():
        return None

    original_text = response_text
    candidate = original_text.strip()

    fenced = _FENCED_JSON.fullmatch(candidate)
    if fenced is not None:
        candidate = fenced.group(1).strip()

    if _is_valid_envelope_text(candidate):
        return None

    last_non_empty_line = next(
        (line.strip() for line in reversed(original_text.splitlines()) if line.strip()),
        "",
    )
    if _is_valid_envelope_text(last_non_empty_line):
        return last_non_empty_line

    return _error_reply(original_text)


def register(ctx: Any) -> None:
    ctx.register_hook("transform_llm_output", _on_transform_llm_output)
