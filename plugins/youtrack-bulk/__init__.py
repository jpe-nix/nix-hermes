"""Slack-approved bulk issue updates for YouTrack."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
import html
import json
import logging
import os
from pathlib import Path
import re
import secrets
from typing import Any
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

_ISSUE_ID = re.compile(r"^[A-Z][A-Z0-9_]*-[0-9]+$")
_BATCH_ID = re.compile(r"^[0-9a-f]{8}$")
_ISSUE_FIELDS = "idReadable,summary,customFields(name,value(name))"
_REQUEST_TIMEOUT = 30
_MAX_ISSUES = 25
_BATCH_TTL = timedelta(hours=4)
_APPROVAL_MESSAGE = (
    "Batch {batch_id} is not approved yet: the approver must react ✅ on the card."
)
_LOGGER = logging.getLogger(__name__)


def _setting(name: str) -> str:
    """Read a profile setting through the Hermes secret scope, which holds the routed profile's .env
    values in a multiplexed gateway; outside Hermes the process environment is the only source.
    UnscopedSecretError propagates: a read outside a profile scope is a call-site bug, not a missing setting."""
    try:
        from agent.secret_scope import get_secret
    except ImportError:
        return os.environ.get(name, "")
    return get_secret(name, "") or ""


def _config() -> dict[str, str] | None:
    """Return configured endpoints and credentials without exposing them."""
    names = (
        "YOUTRACK_URL",
        "YOUTRACK_TOKEN",
        "SLACK_BOT_TOKEN",
        "YOUTRACK_APPROVALS_CHANNEL",
        "YOUTRACK_APPROVER_USER",
    )
    values = {name: _setting(name).strip() for name in names}
    if any(not value for value in values.values()):
        return None
    values["YOUTRACK_URL"] = values["YOUTRACK_URL"].rstrip("/")
    return values


def _approval_config() -> dict[str, str] | None:
    names = (
        "SLACK_BOT_TOKEN",
        "YOUTRACK_APPROVALS_CHANNEL",
        "YOUTRACK_APPROVER_USER",
    )
    values = {name: _setting(name).strip() for name in names}
    return None if any(not value for value in values.values()) else values


def _state_dir() -> Path:
    configured = os.environ.get("YOUTRACK_BULK_STATE_DIR", "").strip()
    if configured:
        return Path(configured).expanduser()

    # Hermes' plugin data directory survives plugin updates. The import is
    # lazy so the plugin's standard-library tests do not need Hermes installed.
    try:
        from plugins.plugin_storage import plugin_data_dir

        return Path(plugin_data_dir("youtrack-bulk"))
    except (ImportError, AttributeError, FileNotFoundError):
        hermes_home = os.environ.get("HERMES_HOME", "").strip()
        home = Path(hermes_home).expanduser() if hermes_home else Path.home() / ".hermes"
        return home / "youtrack-bulk"


def _api_json(
    url: str,
    token: str,
    *,
    method: str = "GET",
    payload: Mapping[str, Any] | None = None,
) -> Any:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    request = Request(url, data=body, headers=headers, method=method)
    with urlopen(request, timeout=_REQUEST_TIMEOUT) as response:
        raw = response.read()
    return json.loads(raw.decode("utf-8")) if raw else None


def _slack_call(
    token: str,
    method: str,
    payload: Mapping[str, Any] | None = None,
    *,
    query: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    url = f"https://slack.com/api/{method}"
    if query:
        url = f"{url}?{urlencode(query)}"
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json; charset=utf-8"
    request = Request(url, data=body, headers=headers, method="POST" if body else "GET")
    with urlopen(request, timeout=_REQUEST_TIMEOUT) as response:
        decoded = json.loads(response.read().decode("utf-8"))
    if not isinstance(decoded, dict) or decoded.get("ok") is not True:
        raise ValueError("Slack API request failed")
    return decoded


def _display_value(value: Any) -> str:
    if value is None:
        return ""
    display = " ".join(str(value).split())
    return "" if display.casefold() in {"", "undefined", "null", "none"} else display


def _issue_state_value(issue: Mapping[str, Any]) -> str:
    custom_fields = issue.get("customFields", [])
    if not isinstance(custom_fields, list):
        return ""
    for field in custom_fields:
        if not isinstance(field, Mapping) or field.get("name") != "State":
            continue
        value = field.get("value")
        if isinstance(value, Mapping):
            return _display_value(value.get("name"))
        return _display_value(value)
    return ""


def _issue_state(issue: Mapping[str, Any]) -> str:
    state = _issue_state_value(issue)
    if state:
        return state
    return "Unknown"


def _escape_mrkdwn(value: Any) -> str:
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _slack_visible_length(text: str) -> int:
    visible = re.sub(r"<[^|>]+\|([^>]+)>", r"\1", text)
    visible = html.unescape(visible).replace("\\`", "").replace("`", "")
    return len(visible)


def _issue_line(
    base_url: str,
    issue: Mapping[str, Any],
    command_display: str,
    state: str | None = None,
) -> str:
    issue_id = str(issue.get("idReadable", ""))
    summary = _display_value(issue.get("summary"))
    if len(summary) > 60:
        summary = f"{summary[:59]}…"
    summary = _escape_mrkdwn(summary).replace("`", "\\`")
    current_state = _escape_mrkdwn(
        _display_value(state if state is not None else _issue_state_value(issue))
    ).replace("`", "\\`")
    command = _escape_mrkdwn(_display_value(command_display)).replace("`", "\\`")
    line = f"<{base_url}/issue/{issue_id}|{issue_id}>"
    if summary:
        line += f" {summary}"
    if current_state:
        line += f" · {current_state}"
        if command:
            line += f" → {command}"
    elif command:
        line += f" · {command}"
    return line


def _write_batch(batch: Mapping[str, Any]) -> None:
    directory = _state_dir()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{batch['batch_id']}.json"
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(batch, sort_keys=True), encoding="utf-8")
    temporary.replace(path)


def _read_batch(batch_id: str) -> dict[str, Any] | None:
    if not isinstance(batch_id, str) or not _BATCH_ID.fullmatch(batch_id):
        return None
    try:
        value = json.loads((_state_dir() / f"{batch_id}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) and value.get("batch_id") == batch_id else None


def _batch_expired(batch: Mapping[str, Any]) -> bool:
    try:
        expires_at = datetime.fromisoformat(str(batch["expires_at"]).replace("Z", "+00:00"))
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
    except (KeyError, TypeError, ValueError):
        return True
    return datetime.now(timezone.utc) >= expires_at.astimezone(timezone.utc)


def _not_configured() -> dict[str, Any]:
    return {"ok": False, "error": "not-configured"}


def _upstream_error(error: Exception, url: str) -> dict[str, Any]:
    """Log safe request diagnostics and return the stable upstream error shape."""
    status = error.code if isinstance(error, HTTPError) else None
    if not isinstance(status, int):
        status = None
    try:
        path = urlsplit(url).path or "/"
    except ValueError:
        path = "/"
    _LOGGER.warning(
        "upstream request failed: exception=%s http_status=%s path=%s",
        type(error).__name__,
        status if status is not None else "none",
        path,
    )
    result: dict[str, Any] = {"ok": False, "error": "upstream-error"}
    if status is not None:
        result["http_status"] = status
    return result


def _approval_block(
    batch_id: str, batch: Mapping[str, Any] | None = None
) -> str | None:
    if batch is None:
        batch = _read_batch(batch_id)
    if batch is None:
        return f"Batch {batch_id} is unknown and cannot be applied."
    if _batch_expired(batch):
        return f"Batch {batch_id} has expired and cannot be applied."

    config = _approval_config()
    channel = batch.get("channel")
    timestamp = batch.get("ts")
    if (
        config is None
        or channel != config["YOUTRACK_APPROVALS_CHANNEL"]
        or not isinstance(timestamp, str)
        or not timestamp
    ):
        return _APPROVAL_MESSAGE.format(batch_id=batch_id)

    try:
        response = _slack_call(
            config["SLACK_BOT_TOKEN"],
            "reactions.get",
            query={"channel": channel, "timestamp": timestamp, "full": "true"},
        )
        message = response.get("message")
        reactions = message.get("reactions", []) if isinstance(message, Mapping) else []
        approved = any(
            isinstance(reaction, Mapping)
            and reaction.get("name") == "white_check_mark"
            and isinstance(reaction.get("users"), list)
            and config["YOUTRACK_APPROVER_USER"] in reaction["users"]
            for reaction in reactions
        )
    except Exception as error:
        _upstream_error(error, "https://slack.com/api/reactions.get")
        approved = False
    return None if approved else _APPROVAL_MESSAGE.format(batch_id=batch_id)


def _preview(
    command: str, query: str = "", ids: list[str] | str | None = None
) -> dict[str, Any]:
    config = _config()
    if config is None:
        return _not_configured()
    ids = ids if ids is not None else []
    if isinstance(ids, str):
        raw_ids = ids.strip()
        if not raw_ids:
            return {"ok": False, "error": "invalid-id"}
        if raw_ids.startswith("["):
            try:
                parsed_ids = json.loads(raw_ids)
            except json.JSONDecodeError:
                return {"ok": False, "error": "invalid-id"}
            if not isinstance(parsed_ids, list) or not parsed_ids:
                return {"ok": False, "error": "invalid-id"}
            ids = parsed_ids
        else:
            ids = [issue_id for issue_id in re.split(r"[\s,]+", raw_ids) if issue_id]
            if not ids:
                return {"ok": False, "error": "invalid-id"}
    has_query = isinstance(query, str) and bool(query.strip())
    has_ids = bool(ids)
    if has_query == has_ids:
        return {"ok": False, "error": "invalid-selection"}
    if not isinstance(command, str) or not command.strip():
        return {"ok": False, "error": "invalid-command"}
    if "delete" in command.lower():
        return {"ok": False, "error": "delete-refused"}

    if has_ids:
        if not isinstance(ids, list) or any(
            not isinstance(issue_id, str) or not _ISSUE_ID.fullmatch(issue_id) for issue_id in ids
        ):
            return {"ok": False, "error": "invalid-id"}
        resolved_ids = list(dict.fromkeys(ids))
        if len(resolved_ids) > _MAX_ISSUES:
            return {"ok": False, "error": "too-many", "count": len(resolved_ids)}
        issues = []
        request_url = ""
        try:
            for issue_id in resolved_ids:
                request_url = (
                    f"{config['YOUTRACK_URL']}/api/issues/{quote(issue_id, safe='')}"
                    f"?fields={_ISSUE_FIELDS}"
                )
                issue = _api_json(request_url, config["YOUTRACK_TOKEN"])
                if (
                    not isinstance(issue, Mapping)
                    or not isinstance(issue.get("idReadable"), str)
                    or not _ISSUE_ID.fullmatch(issue["idReadable"])
                ):
                    return _upstream_error(ValueError("invalid issue response"), request_url)
                issues.append(issue)
        except Exception as error:
            return _upstream_error(error, request_url)
    else:
        params = urlencode(
            (("query", query.strip()), ("$top", "26"), ("fields", _ISSUE_FIELDS)),
            safe="$(),",
        )
        request_url = f"{config['YOUTRACK_URL']}/api/issues?{params}"
        try:
            issues = _api_json(request_url, config["YOUTRACK_TOKEN"])
        except Exception as error:
            return _upstream_error(error, request_url)
        if not isinstance(issues, list):
            return _upstream_error(ValueError("invalid issue list response"), request_url)
        if any(
            not isinstance(issue, Mapping)
            or not isinstance(issue.get("idReadable"), str)
            or not _ISSUE_ID.fullmatch(issue["idReadable"])
            for issue in issues
        ):
            return _upstream_error(ValueError("invalid issue response"), request_url)

    count = len(issues)
    if count > _MAX_ISSUES:
        return {"ok": False, "error": "too-many", "count": count}
    if not count:
        return {"ok": False, "error": "no-issues"}
    batch_id = secrets.token_hex(4)
    command_display = _display_value(command)
    # The card shows a cut command so a long one cannot push the card past 400 characters.
    if len(command_display) > 60:
        command_display = f"{command_display[:59]}…"
    search_query = quote(
        f"issue id: {','.join(issue['idReadable'] for issue in issues)}", safe=""
    )
    batch_link = (
        f"<{config['YOUTRACK_URL']}/issues?q={search_query}|{count} issues>"
    )
    created = datetime.now(timezone.utc)
    expires_at = created + _BATCH_TTL
    expires_time = expires_at.astimezone(ZoneInfo("America/New_York")).strftime("%H:%M")
    header_command = _escape_mrkdwn(command_display).replace("`", "\\`")
    header = f"{batch_link} · `{header_command}` · Batch {batch_id}"
    footer = f"React ✅ to apply · expires {expires_time} ET"
    item_lines = [
        _issue_line(config["YOUTRACK_URL"], issue, command_display) for issue in issues
    ]
    shown_items: list[str] = []
    for item_line in item_lines[:5]:
        candidate_items = [*shown_items, item_line]
        remaining = count - len(candidate_items)
        candidate_lines = [header, *candidate_items]
        if remaining:
            candidate_lines.append(f"…and {remaining} more")
        candidate_lines.append(footer)
        if _slack_visible_length("\n".join(candidate_lines)) > 400:
            break
        shown_items.append(item_line)

    lines = [header, *shown_items]
    remaining = count - len(shown_items)
    if remaining:
        lines.append(f"…and {remaining} more")
    lines.append(footer)
    card_text = "\n".join(lines)
    if _slack_visible_length(card_text) > 400:
        return {"ok": False, "error": "card-too-long"}
    slack_url = "https://slack.com/api/chat.postMessage"
    try:
        slack_response = _slack_call(
            config["SLACK_BOT_TOKEN"],
            "chat.postMessage",
            {
                "channel": config["YOUTRACK_APPROVALS_CHANNEL"],
                "text": card_text,
                "mrkdwn": True,
            },
        )
        card_ts = slack_response.get("ts")
        card_channel = slack_response.get("channel")
        if not all(isinstance(value, str) and value for value in (card_ts, card_channel)):
            return _upstream_error(ValueError("invalid Slack response"), slack_url)
    except Exception as error:
        return _upstream_error(error, slack_url)

    batch = {
        "batch_id": batch_id,
        "command": command.strip(),
        "ids": [issue["idReadable"] for issue in issues],
        # The channel Slack reports for the posted card, so apply reads reactions where the card is.
        "channel": card_channel,
        "ts": card_ts,
        "created_at": created.isoformat(),
        "expires_at": expires_at.isoformat(),
        "applied": False,
    }
    try:
        _write_batch(batch)
    except OSError:
        return {"ok": False, "error": "state-error"}
    return {"ok": True, "batch_id": batch_id, "count": count, "ids": batch["ids"], "card_ts": card_ts}


def _apply(batch_id: str) -> dict[str, Any]:
    batch = _read_batch(batch_id)
    if batch is None:
        return {"ok": False, "error": "unknown-batch"}
    if _batch_expired(batch):
        return {"ok": False, "error": "expired"}
    if batch.get("applied") is True:
        return {"ok": False, "error": "already-applied"}
    command = batch.get("command")
    ids = batch.get("ids")
    if (
        not isinstance(command, str)
        or not isinstance(ids, list)
        or not ids
        or len(ids) > _MAX_ISSUES
        or any(not isinstance(issue_id, str) or not _ISSUE_ID.fullmatch(issue_id) for issue_id in ids)
    ):
        return {"ok": False, "error": "unknown-batch"}

    approval_message = _approval_block(batch_id, batch)
    if approval_message is not None:
        return {"ok": False, "error": "not-approved", "message": approval_message}

    config = _config()
    if config is None:
        return _not_configured()

    command_url = f"{config['YOUTRACK_URL']}/api/commands"
    try:
        _api_json(
            command_url,
            config["YOUTRACK_TOKEN"],
            method="POST",
            payload={"query": command, "issues": [{"idReadable": issue_id} for issue_id in ids]},
        )
    except Exception as error:
        return _upstream_error(error, command_url)

    # Persist this before readback and Slack delivery so a successful command
    # cannot be applied twice if a later notification step fails.
    batch["applied"] = True
    try:
        _write_batch(batch)
    except OSError:
        return {"ok": False, "error": "state-error"}

    items = []
    request_url = ""
    try:
        for issue_id in ids:
            request_url = (
                f"{config['YOUTRACK_URL']}/api/issues/{quote(issue_id, safe='')}"
                f"?fields={_ISSUE_FIELDS}"
            )
            issue = _api_json(request_url, config["YOUTRACK_TOKEN"])
            if not isinstance(issue, Mapping):
                raise ValueError("YouTrack returned an invalid issue")
            items.append(
                {
                    "id": issue["idReadable"],
                    "summary": str(issue.get("summary", "")),
                    "state": _issue_state(issue),
                }
            )
    except Exception as error:
        return _upstream_error(error, request_url)

    reply = "\n".join(
        f"• <{config['YOUTRACK_URL']}/issue/{item['id']}|{item['id']}> "
        f"{_escape_mrkdwn(item['summary'])} · {_escape_mrkdwn(item['state'])}"
        for item in items
    )
    slack_url = "https://slack.com/api/chat.postMessage"
    try:
        _slack_call(
            config["SLACK_BOT_TOKEN"],
            "chat.postMessage",
            {
                "channel": batch["channel"],
                "thread_ts": batch["ts"],
                "text": reply,
                "mrkdwn": True,
            },
        )
    except Exception as error:
        return _upstream_error(error, slack_url)
    return {"ok": True, "batch_id": batch_id, "items": items}


def _on_pre_tool_call(tool_name: str = "", args: Any = None, **_: Any) -> dict[str, str] | None:
    if tool_name != "youtrack_bulk_apply":
        return None
    batch_id = args.get("batch_id") if isinstance(args, Mapping) else None
    if not isinstance(batch_id, str):
        batch_id = "unknown"
    message = _approval_block(batch_id)
    return {"action": "block", "message": message} if message is not None else None


def _preview_handler(args: dict[str, Any], **_: Any) -> str:
    if not isinstance(args, Mapping):
        return json.dumps({"ok": False, "error": "invalid-arguments"})
    return json.dumps(_preview(args.get("command", ""), args.get("query", ""), args.get("ids", [])))


def _apply_handler(args: dict[str, Any], **_: Any) -> str:
    if not isinstance(args, Mapping):
        return json.dumps({"ok": False, "error": "invalid-arguments"})
    return json.dumps(_apply(args.get("batch_id", "")))


def register(ctx: Any) -> None:
    ctx.register_tool(
        name="youtrack_bulk_preview",
        toolset="youtrack-bulk",
        schema={
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "YouTrack command to apply after approval."},
                "query": {"type": "string", "description": "YouTrack search query; use this or ids."},
                "ids": {
                    "anyOf": [
                        {"type": "array", "items": {"type": "string"}},
                        {"type": "string"},
                    ],
                    "description": "Array of readable issue keys; use this or query; a comma-separated string is also accepted.",
                },
            },
            "required": ["command"],
            "additionalProperties": False,
        },
        handler=_preview_handler,
    )
    ctx.register_tool(
        name="youtrack_bulk_apply",
        toolset="youtrack-bulk",
        schema={
            "type": "object",
            "properties": {"batch_id": {"type": "string", "description": "Batch ID returned by preview."}},
            "required": ["batch_id"],
            "additionalProperties": False,
        },
        handler=_apply_handler,
    )
    ctx.register_hook("pre_tool_call", _on_pre_tool_call)
