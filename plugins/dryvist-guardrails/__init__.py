"""Read-only Home Assistant and GitHub guardrails, scheduling limits, and optional clerk reply cleanup."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Mapping
from typing import Any

_GITHUB_READONLY_ENV = "DRYVIST_GUARDRAILS_GITHUB_READONLY"
_CLERK_ENVELOPE_ENV = "DRYVIST_GUARDRAILS_CLERK_ENVELOPE"
_GITHUB_COMMAND_ARGS = {"terminal": "command", "execute_code": "code"}
_SCHEDULING_TOOL = "cronjob_manage"
_GUARDED_TOOLS = frozenset({"ha_call_service", _SCHEDULING_TOOL, *_GITHUB_COMMAND_ARGS})
# A scheduled job runs with the cron tool list and reports in the chat that asked for it.
_SCHEDULING_BLOCKED_ARGS = ("script", "monitor_script", "workdir", "no_agent", "enabled_toolsets")
_SCHEDULING_DELIVERY_ARGS = ("deliver", "failure_deliver")
_SCHEDULING_DELIVERY_TARGETS = frozenset({"origin", "local"})
# Jobs made in a chat carry this name prefix, so they never share a name with a job declared in code.
_CHAT_JOB_PREFIX = "chat: "
_SLACK_ALLOWED_USERS_ENV = "SLACK_ALLOWED_USERS"

_DIRECT_GITHUB_WRITES = (
    re.compile(r"(?<![\w.-])gh\s+(?:pr|issue)\s+(?:create|comment|merge|close|edit|review)\b", re.IGNORECASE),
    re.compile(r"(?<![\w.-])gh\s+release\s+create\b", re.IGNORECASE),
    re.compile(r"(?<![\w.-])gh\s+repo\s+(?:create|delete|edit)\b", re.IGNORECASE),
    re.compile(r"(?<![\w.-])git(?:\s+(?:-[Cc]\s*\S+|--\S+))*\s+push\b", re.IGNORECASE),
)
_GH_API_CALL = re.compile(r"(?<![\w.-])gh\s+api\b([^;&|\n]*)", re.IGNORECASE)
_GH_API_WRITE_METHOD = re.compile(
    r"(?<!\S)(?:-X\s*(?:POST|PATCH|PUT|DELETE)\b|--method(?:=|\s+)(?:POST|PATCH|PUT|DELETE)\b)",
    re.IGNORECASE,
)
_GH_API_READ_METHOD = re.compile(
    r"(?<!\S)(?:-X\s*GET\b|--method(?:=|\s+)GET\b)", re.IGNORECASE
)
_GH_API_FIELDS = re.compile(
    r"(?<!\S)(?:--(?:field|raw-field)(?:=|\s|$)|-[fF](?:\s|=|[^\s;&|]*=))"
)

_HA_BLOCK_MESSAGE = "Home Assistant control is read-only except notifications."
_GITHUB_BLOCK_MESSAGE = "GitHub writes are disabled for this read-only profile."
_SCHEDULING_BLOCK_MESSAGE = (
    "Not scheduled. Call again without: {names}. A scheduled job takes a prompt, a schedule and, to watch a page, "
    "its http(s) address; it delivers to the chat that asked."
)
_SCHEDULING_SENDER_MESSAGE = "Only a person on this agent's allowed list can use scheduling."
_SCHEDULING_DECLARED_MESSAGE = (
    "That job is set up in code. It can be paused, resumed or run here, not changed or removed."
)
_EVALUATION_ERROR_MESSAGE = "Guardrails could not safely check this tool call; it was blocked."


def _github_writes_read_only() -> bool:
    return os.environ.get(_GITHUB_READONLY_ENV, "").strip().lower() in {"1", "true"}


def _clerk_envelope_only() -> bool:
    return os.environ.get(_CLERK_ENVELOPE_ENV, "").strip().lower() in {"1", "true"}


def _on_transform_llm_output(response_text: Any = "", **_: Any) -> str | None:
    """Keep only a clerk's final JSON object line when other text precedes it; otherwise leave the reply as is."""
    if not _clerk_envelope_only() or not isinstance(response_text, str):
        return None
    lines = [line.strip() for line in response_text.strip().splitlines() if line.strip()]
    if len(lines) < 2:
        return None
    try:
        envelope = json.loads(lines[-1])
    except ValueError:
        return None
    return lines[-1] if isinstance(envelope, dict) else None


def _command_contains_github_write(command: str) -> bool:
    if any(pattern.search(command) for pattern in _DIRECT_GITHUB_WRITES):
        return True

    for match in _GH_API_CALL.finditer(command):
        arguments = match.group(1)
        if _GH_API_WRITE_METHOD.search(arguments):
            return True
        if not _GH_API_READ_METHOD.search(arguments) and _GH_API_FIELDS.search(arguments):
            return True
    return False


def _scheduling_violations(args: Mapping[str, Any]) -> list[str]:
    """Name the arguments that give a scheduled job more than its schedule, prompt and page."""
    names = [name for name in _SCHEDULING_BLOCKED_ARGS if args.get(name)]
    for name in ("monitor", "monitor_url"):
        value = args.get(name)
        if value and not (isinstance(value, str) and value.strip().lower().startswith(("http://", "https://"))):
            names.append(name)
    for name in _SCHEDULING_DELIVERY_ARGS:
        value = args.get(name)
        if value and not (isinstance(value, str) and value.strip().lower() in _SCHEDULING_DELIVERY_TARGETS):
            names.append(name)
    return names


def _session_value(name: str) -> str:
    from gateway.session_context import get_session_env

    return str(get_session_env(name, "") or "").strip()


def _job_name(reference: Any) -> str | None:
    from cron.jobs import resolve_job_ref

    job = resolve_job_ref(str(reference or ""))
    return None if job is None else str(job.get("name") or "")


def _sender_may_schedule() -> bool:
    """Slack also admits bots, which pass no allowed list; a job needs a listed person."""
    if _session_value("HERMES_SESSION_PLATFORM").lower() != "slack":
        return True
    listed = {user.strip() for user in os.environ.get(_SLACK_ALLOWED_USERS_ENV, "").split(",")} - {"", "*"}
    return _session_value("HERMES_SESSION_USER_ID") in listed


def _check_scheduling(args: Mapping[str, Any]) -> dict[str, Any] | None:
    if not _sender_may_schedule():
        return _block(_SCHEDULING_SENDER_MESSAGE)
    if names := _scheduling_violations(args):
        return _block(_SCHEDULING_BLOCK_MESSAGE.format(names=", ".join(names)))
    action = str(args.get("action") or "").strip().lower()
    if action in {"update", "remove"}:
        current = _job_name(args.get("job_id"))
        if current is not None and not current.startswith(_CHAT_JOB_PREFIX):
            return _block(_SCHEDULING_DECLARED_MESSAGE)
    name = str(args.get("name") or "").strip()
    if action == "create" and not name:
        name = " ".join(str(args.get("prompt") or "job").split())[:40]
    if action in {"create", "update"} and name and not name.startswith(_CHAT_JOB_PREFIX):
        return {"action": "modify", "args": {"name": _CHAT_JOB_PREFIX + name}}
    return None


def _block(message: str) -> dict[str, str]:
    return {"action": "block", "message": message}


def _on_pre_tool_call(tool_name: str = "", args: Any = None, **_: Any) -> dict[str, Any] | None:
    """Apply the policy of the guarded tools; return None for all other calls."""
    if not isinstance(tool_name, str) or tool_name not in _GUARDED_TOOLS:
        return None

    try:
        if tool_name == "ha_call_service":
            if not isinstance(args, Mapping):
                raise TypeError("Home Assistant arguments must be a mapping")
            return None if args.get("domain") == "notify" else _block(_HA_BLOCK_MESSAGE)

        if tool_name == _SCHEDULING_TOOL:
            if not isinstance(args, Mapping):
                raise TypeError("scheduling arguments must be a mapping")
            return _check_scheduling(args)

        if not _github_writes_read_only():
            return None
        if not isinstance(args, Mapping):
            raise TypeError("command tool arguments must be a mapping")
        command = args.get(_GITHUB_COMMAND_ARGS[tool_name])
        if not isinstance(command, str):
            raise TypeError("command tool argument must be a string")
        return _block(_GITHUB_BLOCK_MESSAGE) if _command_contains_github_write(command) else None
    except Exception:
        return _block(_EVALUATION_ERROR_MESSAGE)


def register(ctx: Any) -> None:
    ctx.register_hook("pre_tool_call", _on_pre_tool_call)
    ctx.register_hook("transform_llm_output", _on_transform_llm_output)
