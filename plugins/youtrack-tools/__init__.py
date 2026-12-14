"""Deterministic issue paging and link management for YouTrack."""

from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Mapping
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from math import isfinite
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

_ISSUE_ID = re.compile(r"^[A-Z][A-Z0-9_]*-[0-9]+$")
_PAGE_FIELDS = "idReadable,summary,created,links(direction,linkType(name),issues(idReadable)),customFields(name,value(name,login,text))"
_LINK_FIELDS = "direction,linkType(name),issues(idReadable)"
_LINK_PHRASES = frozenset(
    {
        "subtask of",
        "parent for",
        "relates to",
        "depends on",
        "is required for",
        "duplicates",
        "is duplicated by",
    }
)
_MAX_ANCESTOR_HOPS = 20
_MAX_REQUEST_ATTEMPTS = 4
_RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})
_MAX_RETRY_DELAY = 30


class _RequestError(Exception):
    """A YouTrack request failed without exposing request details."""


class _AncestorLimit(Exception):
    """The parent chain exceeded the cycle-check limit."""


def _retry_delay(error: HTTPError, attempt: int) -> float:
    retry_after = error.headers.get("Retry-After") if error.headers else None
    if retry_after is not None:
        try:
            delay = float(retry_after)
        except ValueError:
            try:
                retry_at = parsedate_to_datetime(retry_after)
                if retry_at.tzinfo is None:
                    retry_at = retry_at.replace(tzinfo=timezone.utc)
                delay = (retry_at - datetime.now(timezone.utc)).total_seconds()
            except (TypeError, ValueError, OverflowError):
                delay = float(2**attempt)
        if not isfinite(delay) or delay < 0:
            delay = float(2**attempt)
    else:
        delay = float(2**attempt)
    return min(max(delay, 0), _MAX_RETRY_DELAY)


def _configured() -> bool:
    return bool(os.environ.get("YOUTRACK_URL", "").strip()) and bool(
        os.environ.get("YOUTRACK_TOKEN", "").strip()
    )


def _valid_issue_ids(*issue_ids: str) -> bool:
    return all(isinstance(issue_id, str) and _ISSUE_ID.fullmatch(issue_id) for issue_id in issue_ids)


def _request(
    method: str,
    path: str,
    *,
    params: Mapping[str, str | int] | None = None,
    payload: Mapping[str, Any] | None = None,
) -> Any:
    base_url = os.environ.get("YOUTRACK_URL", "").rstrip("/")
    token = os.environ.get("YOUTRACK_TOKEN", "")
    if not base_url or not token:
        raise _RequestError

    url = f"{base_url}{path}"
    if params:
        url = f"{url}?{urlencode(params)}"
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method=method,
    )
    for attempt in range(_MAX_REQUEST_ATTEMPTS):
        try:
            with urlopen(request, timeout=30) as response:
                raw = response.read()
            break
        except HTTPError as error:
            if error.code not in _RETRYABLE_STATUS_CODES or attempt == _MAX_REQUEST_ATTEMPTS - 1:
                raise _RequestError from None
            time.sleep(_retry_delay(error, attempt + 1))
        except (OSError, URLError, TimeoutError):
            raise _RequestError from None

    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise _RequestError from None


def _issue_links(issue: str) -> list[dict[str, Any]]:
    result = _request(
        "GET",
        f"/api/issues/{issue}/links",
        params={"fields": _LINK_FIELDS},
    )
    if not isinstance(result, list):
        raise _RequestError
    return result


def _inward_subtask_ids(links: list[dict[str, Any]]) -> list[str]:
    if not isinstance(links, list):
        return []
    parents: list[str] = []
    for link in links:
        if not isinstance(link, Mapping) or str(link.get("direction", "")).upper() != "INWARD":
            continue
        link_type = link.get("linkType")
        if not isinstance(link_type, Mapping) or str(link_type.get("name", "")).lower() != "subtask":
            continue
        issues = link.get("issues")
        if not isinstance(issues, list):
            continue
        parents.extend(
            issue["idReadable"]
            for issue in issues
            if isinstance(issue, Mapping) and isinstance(issue.get("idReadable"), str)
        )
    return parents


def _has_cycle(child: str, parent: str) -> bool:
    pending = [parent]
    visited = {parent}
    hops = 0
    while pending and hops < _MAX_ANCESTOR_HOPS:
        current = pending.pop(0)
        ancestors = _inward_subtask_ids(_issue_links(current))
        hops += 1
        if child in ancestors:
            return True
        for ancestor in ancestors:
            if ancestor not in visited:
                visited.add(ancestor)
                pending.append(ancestor)
    if pending:
        raise _AncestorLimit
    return False


def _field_value(fields: Any, field_name: str) -> Any:
    if not isinstance(fields, list):
        return None
    for field in fields:
        if not isinstance(field, Mapping) or field.get("name") != field_name:
            continue
        return _normalise_field_value(field.get("value"))
    return None


def _normalise_field_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        for key in ("name", "login", "text"):
            if value.get(key) is not None:
                return value[key]
        return None
    if isinstance(value, list):
        return [_normalise_field_value(item) for item in value]
    return value


def _link_result(link: Mapping[str, Any]) -> dict[str, Any]:
    link_type = link.get("linkType")
    linked_issues = link.get("issues")
    return {
        "type": link_type.get("name") if isinstance(link_type, Mapping) else None,
        "direction": link.get("direction"),
        "ids": [
            issue["idReadable"]
            for issue in linked_issues
            if isinstance(issue, Mapping) and isinstance(issue.get("idReadable"), str)
        ]
        if isinstance(linked_issues, list)
        else [],
    }


def youtrack_page(query: str, cursor: int = 0) -> dict[str, Any]:
    """Return one page of matching issues and the next offset, if any."""
    if not _configured():
        return {"ok": False, "error": "not-configured"}
    try:
        issues = _request(
            "GET",
            "/api/issues",
            params={
                "query": query,
                "$skip": cursor,
                "$top": 50,
                "fields": _PAGE_FIELDS,
            },
        )
        if not isinstance(issues, list):
            raise _RequestError
    except _RequestError:
        return {"ok": False, "error": "request-failed"}

    items = [
        {
            "id": issue.get("idReadable"),
            "summary": issue.get("summary"),
            "parent": next(iter(_inward_subtask_ids(issue.get("links", []))), None),
            "created": issue.get("created"),
            "state": _field_value(issue.get("customFields"), "State"),
            "type": _field_value(issue.get("customFields"), "Type"),
            "priority": _field_value(issue.get("customFields"), "Priority"),
            "assignee": _field_value(issue.get("customFields"), "Assignee"),
        }
        for issue in issues
        if isinstance(issue, Mapping)
    ]
    return {
        "ok": True,
        "items": items,
        "next_cursor": cursor + 50 if len(issues) == 50 else None,
    }


def youtrack_set_parent(child: str, parent: str) -> dict[str, Any]:
    """Make CHILD a subtask of PARENT and return the parent read back from YouTrack."""
    if not _configured():
        return {"ok": False, "error": "not-configured"}
    if not _valid_issue_ids(child, parent):
        return {"ok": False, "error": "bad-id"}
    if child == parent:
        return {"ok": False, "error": "cycle"}

    try:
        if _has_cycle(child, parent):
            return {"ok": False, "error": "cycle"}
        _request(
            "POST",
            "/api/commands",
            payload={"query": f"subtask of {parent}", "issues": [{"idReadable": child}]},
        )
        readback = _inward_subtask_ids(_issue_links(child))
    except _AncestorLimit:
        return {"ok": False, "error": "ancestor-limit"}
    except _RequestError:
        return {"ok": False, "error": "request-failed"}

    actual_parent = readback[0] if readback else None
    if actual_parent != parent:
        return {"ok": False, "error": "readback-mismatch", "parent": actual_parent}
    return {"ok": True, "child": child, "parent": actual_parent}


def youtrack_remove_link(issue: str, link: str, other: str) -> dict[str, Any]:
    """Remove an allowed link from ISSUE to OTHER and return ISSUE's links."""
    if not _configured():
        return {"ok": False, "error": "not-configured"}
    if not _valid_issue_ids(issue, other):
        return {"ok": False, "error": "bad-id"}
    if link not in _LINK_PHRASES:
        return {"ok": False, "error": "unknown-link"}

    try:
        _request(
            "POST",
            "/api/commands",
            payload={"query": f"remove {link} {other}", "issues": [{"idReadable": issue}]},
        )
        links = _issue_links(issue)
    except _RequestError:
        return {"ok": False, "error": "request-failed"}

    return {
        "ok": True,
        "issue": issue,
        "links": [_link_result(link) for link in links if isinstance(link, Mapping)],
    }


def _handle_page(params: dict[str, Any], **kwargs: Any) -> str:
    del kwargs
    return json.dumps(youtrack_page(**params))


def _handle_set_parent(params: dict[str, Any], **kwargs: Any) -> str:
    del kwargs
    return json.dumps(youtrack_set_parent(**params))


def _handle_remove_link(params: dict[str, Any], **kwargs: Any) -> str:
    del kwargs
    return json.dumps(youtrack_remove_link(**params))


_PAGE_SCHEMA = {
    "name": "youtrack_page",
    "description": "List matching YouTrack issues and return the next paging cursor.",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "YouTrack search query."},
            "cursor": {"type": "integer", "description": "Offset returned by the prior page."},
        },
        "required": ["query"],
    },
}
_SET_PARENT_SCHEMA = {
    "name": "youtrack_set_parent",
    "description": "Make CHILD a subtask of PARENT; return the parent read back from YouTrack.",
    "parameters": {
        "type": "object",
        "properties": {
            "child": {"type": "string", "description": "Readable ID of the child issue."},
            "parent": {"type": "string", "description": "Readable ID of the parent issue."},
        },
        "required": ["child", "parent"],
    },
}
_REMOVE_LINK_SCHEMA = {
    "name": "youtrack_remove_link",
    "description": "Remove an allowed link from ISSUE to OTHER and return ISSUE's links.",
    "parameters": {
        "type": "object",
        "properties": {
            "issue": {"type": "string", "description": "Readable ID of the issue to update."},
            "link": {
                "type": "string",
                "enum": sorted(_LINK_PHRASES),
                "description": "Allowed YouTrack link command phrase.",
            },
            "other": {"type": "string", "description": "Readable ID of the linked issue."},
        },
        "required": ["issue", "link", "other"],
    },
}


def register(ctx: Any) -> None:
    """Register the YouTrack tools with the Hermes plugin context."""
    ctx.register_tool(
        name="youtrack_page",
        toolset="youtrack-tools",
        schema=_PAGE_SCHEMA,
        handler=_handle_page,
    )
    ctx.register_tool(
        name="youtrack_set_parent",
        toolset="youtrack-tools",
        schema=_SET_PARENT_SCHEMA,
        handler=_handle_set_parent,
    )
    ctx.register_tool(
        name="youtrack_remove_link",
        toolset="youtrack-tools",
        schema=_REMOVE_LINK_SCHEMA,
        handler=_handle_remove_link,
    )
