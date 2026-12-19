"""Deterministic issue paging, creation, and link management for YouTrack."""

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
_MAX_BATCH_SIZE = 20
_SEARCH_PAGE_SIZE = 42
_PROJECT_FIELD_TYPES = {
    "EnumProjectCustomField": ("SingleEnumIssueCustomField", "MultiEnumIssueCustomField"),
    "StateProjectCustomField": ("StateIssueCustomField", None),
    "UserProjectCustomField": ("SingleUserIssueCustomField", "MultiUserIssueCustomField"),
    "OwnedProjectCustomField": ("SingleOwnedIssueCustomField", "MultiOwnedIssueCustomField"),
    "VersionProjectCustomField": ("SingleVersionIssueCustomField", "MultiVersionIssueCustomField"),
    "BuildProjectCustomField": ("SingleBuildIssueCustomField", "MultiBuildIssueCustomField"),
}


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


def _setting(name: str) -> str:
    """Read a profile setting through the Hermes secret scope, which holds the routed profile's .env
    values in a multiplexed gateway; outside Hermes the process environment is the only source.
    UnscopedSecretError propagates: a read outside a profile scope is a call-site bug, not a missing setting."""
    try:
        from agent.secret_scope import get_secret
    except ImportError:
        return os.environ.get(name, "")
    return get_secret(name, "") or ""


def _configured() -> bool:
    return bool(_setting("YOUTRACK_URL").strip()) and bool(_setting("YOUTRACK_TOKEN").strip())


def _valid_issue_ids(*issue_ids: str) -> bool:
    return all(isinstance(issue_id, str) and _ISSUE_ID.fullmatch(issue_id) for issue_id in issue_ids)


def _request(
    method: str,
    path: str,
    *,
    params: Mapping[str, str | int] | None = None,
    payload: Mapping[str, Any] | None = None,
) -> Any:
    base_url = _setting("YOUTRACK_URL").rstrip("/")
    token = _setting("YOUTRACK_TOKEN")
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
            retryable = (
                error.code in _RETRYABLE_STATUS_CODES
                and (method.upper() == "GET" or error.code == 429)
                and attempt < _MAX_REQUEST_ATTEMPTS - 1
            )
            delay = _retry_delay(error, attempt + 1) if retryable else None
            error.close()
            if not retryable:
                raise _RequestError from None
            time.sleep(delay)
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


def _project_field_values(project_field: Mapping[str, Any]) -> list[dict[str, Any]]:
    bundle = project_field.get("bundle")
    values = bundle.get("values") if isinstance(bundle, Mapping) else None
    if not isinstance(values, list):
        return []
    return [dict(value) for value in values if isinstance(value, Mapping)]


def _issue_custom_field(project_field: Mapping[str, Any], value_name: str) -> dict[str, Any] | None:
    project_field_type = project_field.get("$type")
    field_types = _PROJECT_FIELD_TYPES.get(project_field_type)
    if field_types is None:
        return None
    field = project_field.get("field")
    field_type = field.get("fieldType") if isinstance(field, Mapping) else None
    is_multi = isinstance(field_type, Mapping) and field_type.get("isMultiValue") is True
    issue_field_type = field_types[1] if is_multi else field_types[0]
    if issue_field_type is None:
        return None

    matching_value = next(
        (
            value
            for value in _project_field_values(project_field)
            if value.get("name", value.get("login")) == value_name
        ),
        None,
    )
    if matching_value is None:
        return None

    value_key = "login" if project_field_type == "UserProjectCustomField" else "name"
    value_entity = {value_key: matching_value.get(value_key, value_name)}
    issue_value: Any = [value_entity] if is_multi else value_entity
    field_name = field.get("name") if isinstance(field, Mapping) else None
    if not isinstance(field_name, str):
        return None
    return {"name": field_name, "$type": issue_field_type, "value": issue_value}


def _find_project_issue(project: str, summary: str) -> dict[str, Any] | None:
    query = f"project: {project}"
    if "'" not in summary:
        query = f"{query} '{summary}'"
    offset = 0
    while True:
        issues = _request(
            "GET",
            "/api/issues",
            params={
                "query": query,
                "$skip": offset,
                "$top": _SEARCH_PAGE_SIZE,
                "fields": "idReadable,summary",
            },
        )
        if not isinstance(issues, list):
            raise _RequestError
        for issue in issues:
            if not isinstance(issue, Mapping) or issue.get("summary") != summary:
                continue
            issue_id = issue.get("idReadable")
            if not isinstance(issue_id, str):
                raise _RequestError
            return {"id": issue_id, "summary": summary, "status": "exists"}
        if len(issues) < _SEARCH_PAGE_SIZE:
            return None
        offset += _SEARCH_PAGE_SIZE


def _project_field_map(project_fields: list[Any]) -> dict[str, Mapping[str, Any]]:
    result: dict[str, Mapping[str, Any]] = {}
    for project_field in project_fields:
        if not isinstance(project_field, Mapping):
            continue
        field = project_field.get("field")
        field_name = field.get("name") if isinstance(field, Mapping) else None
        if isinstance(field_name, str):
            result[field_name] = project_field
    return result


def _field_problems(
    items: list[Mapping[str, Any]], project_fields: Mapping[str, Mapping[str, Any]]
) -> list[dict[str, Any]]:
    problems: list[dict[str, Any]] = []
    reported: set[tuple[str, str]] = set()
    for item in items:
        fields = item.get("fields", {})
        if not isinstance(fields, Mapping):
            continue
        for field_name, value_name in fields.items():
            if not isinstance(field_name, str) or not isinstance(value_name, str):
                continue
            project_field = project_fields.get(field_name)
            allowed = [
                str(value.get("name", value.get("login")))
                for value in _project_field_values(project_field)
                if value.get("name", value.get("login")) is not None
            ] if project_field is not None else []
            field_key = (field_name, value_name)
            if value_name not in allowed and field_key not in reported:
                problems.append({"field": field_name, "value": value_name, "allowed": allowed})
                reported.add(field_key)
    return problems


def _rows_for_batch(
    items: list[Mapping[str, Any]],
    existing: Mapping[str, Mapping[str, Any]],
    created: Mapping[str, Mapping[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in items:
        summary = item["summary"]
        if summary in existing:
            rows.append(dict(existing[summary]))
        elif summary in created:
            row = created[summary]
            if summary in seen:
                rows.append({"id": row.get("id"), "summary": summary, "status": "exists"})
            else:
                rows.append(dict(row))
        seen.add(summary)
    return rows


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


def youtrack_create_issues(
    project: str, items: list[dict[str, Any]], parent: str | None = None
) -> dict[str, Any]:
    """Create, deduplicate, and read back a batch of YouTrack issues."""
    call_started = int(time.time() * 1000)
    if isinstance(items, list) and len(items) > _MAX_BATCH_SIZE:
        return {
            "ok": False,
            "error": "too-many",
            "count": len(items),
            "message": "Split the request into groups of at most 20, such as one epic or one type each.",
        }
    if not _configured():
        return {"ok": False, "error": "not-configured"}
    if not isinstance(project, str) or not project.strip() or not isinstance(items, list) or not items:
        return {"ok": False, "error": "bad-items"}
    if parent is not None and not _valid_issue_ids(parent):
        return {"ok": False, "error": "bad-id"}

    normalized_items: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, Mapping):
            return {"ok": False, "error": "bad-items"}
        summary = item.get("summary")
        description = item.get("description")
        fields = item.get("fields", {})
        if (
            not isinstance(summary, str)
            or not summary.strip()
            or (description is not None and not isinstance(description, str))
            or not isinstance(fields, Mapping)
            or any(not isinstance(name, str) or not isinstance(value, str) for name, value in fields.items())
        ):
            return {"ok": False, "error": "bad-items"}
        normalized_items.append({"summary": summary, "description": description, "fields": fields})

    try:
        projects = _request(
            "GET",
            "/api/admin/projects",
            params={"query": project, "$top": 100, "fields": "id,shortName"},
        )
        if not isinstance(projects, list):
            raise _RequestError
        resolved_project = next(
            (
                entry
                for entry in projects
                if isinstance(entry, Mapping)
                and isinstance(entry.get("shortName"), str)
                and entry["shortName"].casefold() == project.casefold()
            ),
            None,
        )
        project_id = resolved_project.get("id") if isinstance(resolved_project, Mapping) else None
        project_short_name = resolved_project.get("shortName") if isinstance(resolved_project, Mapping) else None
        if not isinstance(project_id, str) or not isinstance(project_short_name, str):
            return {"ok": False, "error": "project-not-found"}

        project_fields_data = _request(
            "GET",
            f"/api/admin/projects/{project_id}/customFields",
            params={
                "$top": 100,
                "fields": "id,$type,field(name,fieldType(isMultiValue)),bundle(values(name,login))",
            },
        )
        if not isinstance(project_fields_data, list):
            raise _RequestError
    except _RequestError:
        return {"ok": False, "error": "request-failed"}

    project_fields = _project_field_map(project_fields_data)
    problems = _field_problems(normalized_items, project_fields)
    if problems:
        return {"ok": False, "error": "invalid-field", "problems": problems}

    field_payloads: dict[str, list[dict[str, Any]]] = {}
    item_by_summary: dict[str, dict[str, Any]] = {}
    summaries: list[str] = []
    for item in normalized_items:
        summary = item["summary"]
        if summary in item_by_summary:
            continue
        item_by_summary[summary] = item
        summaries.append(summary)
        custom_fields: list[dict[str, Any]] = []
        for field_name, value_name in item["fields"].items():
            issue_field = _issue_custom_field(project_fields[field_name], value_name)
            if issue_field is None:
                return {
                    "ok": False,
                    "error": "invalid-field",
                    "problems": [
                        {
                            "field": field_name,
                            "value": value_name,
                            "allowed": [
                                str(value.get("name", value.get("login")))
                                for value in _project_field_values(project_fields[field_name])
                                if value.get("name", value.get("login")) is not None
                            ],
                        }
                    ],
                }
            custom_fields.append(issue_field)
        field_payloads[summary] = custom_fields

    existing: dict[str, dict[str, Any]] = {}
    try:
        for summary in summaries:
            issue = _find_project_issue(project_short_name, summary)
            if issue is not None:
                existing[summary] = issue
    except _RequestError:
        return {"ok": False, "error": "request-failed"}

    created: dict[str, dict[str, Any]] = {}
    created_issues: list[tuple[str, str]] = []
    request_failed = False
    for summary in summaries:
        if summary in existing:
            continue
        item = item_by_summary[summary]
        payload: dict[str, Any] = {
            "project": {"id": project_id},
            "summary": summary,
            "customFields": field_payloads[summary],
        }
        if item["description"] is not None:
            payload["description"] = item["description"]
        try:
            response = _request("POST", "/api/issues", params={"fields": "idReadable"}, payload=payload)
        except _RequestError:
            request_failed = True
            break
        issue_id = response.get("idReadable") if isinstance(response, Mapping) else None
        if not isinstance(issue_id, str) or not _valid_issue_ids(issue_id):
            request_failed = True
            break
        created_issues.append((summary, issue_id))
        created[summary] = {"id": issue_id, "summary": summary, "status": "created", "parent": None}

    if parent is not None and created_issues:
        try:
            _request(
                "POST",
                "/api/commands",
                payload={
                    "query": f"subtask of {parent}",
                    "issues": [{"idReadable": issue_id} for _, issue_id in created_issues],
                },
            )
        except _RequestError:
            request_failed = True

    readback_failed = False
    if created_issues:
        issue_ids = [issue_id for _, issue_id in created_issues]
        try:
            readback = _request(
                "GET",
                "/api/issues",
                params={
                    "query": f"issue id: {', '.join(issue_ids)}",
                    "$top": len(issue_ids),
                    "fields": "idReadable,summary,created,links(direction,linkType(name),issues(idReadable))",
                },
            )
            if not isinstance(readback, list):
                raise _RequestError
        except _RequestError:
            readback = []
            readback_failed = True

        issues_by_id = {
            issue["idReadable"]: issue
            for issue in readback
            if isinstance(issue, Mapping) and isinstance(issue.get("idReadable"), str)
        }
        for summary, issue_id in created_issues:
            issue = issues_by_id.get(issue_id)
            if issue is None:
                created[summary] = {"id": issue_id, "summary": summary, "status": "mismatch", "parent": None}
                continue
            actual_summary = issue.get("summary")
            created_at = issue.get("created")
            parents = _inward_subtask_ids(issue.get("links", []))
            actual_parent = parents[0] if parents else None
            mismatch = (
                actual_summary != summary
                or not isinstance(created_at, int)
                or isinstance(created_at, bool)
                or created_at < call_started
                or actual_parent != parent
            )
            created[summary] = {
                "id": issue_id,
                "summary": actual_summary if isinstance(actual_summary, str) else summary,
                "status": "mismatch" if mismatch else "created",
                "parent": actual_parent,
            }

    rows = _rows_for_batch(normalized_items, existing, created)
    existing_count = sum(row["status"] == "exists" for row in rows)
    created_count = len(created_issues)
    has_mismatch = any(row["status"] == "mismatch" for row in rows)
    if request_failed or readback_failed:
        return {
            "ok": False,
            "error": "request-failed",
            "items": rows,
            "created": created_count,
            "existing": existing_count,
        }
    if has_mismatch:
        return {
            "ok": False,
            "error": "readback-mismatch",
            "items": rows,
            "created": created_count,
            "existing": existing_count,
        }
    return {"ok": True, "items": rows, "created": created_count, "existing": existing_count}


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


def _handle_create_issues(params: dict[str, Any], **kwargs: Any) -> str:
    del kwargs
    return json.dumps(youtrack_create_issues(**params))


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
_CREATE_ISSUES_SCHEMA = {
    "name": "youtrack_create_issues",
    "description": "Create and verify a batch of YouTrack issues.",
    "parameters": {
        "type": "object",
        "properties": {
            "project": {"type": "string", "description": "Project short name."},
            "items": {
                "type": "array",
                "minItems": 1,
                "maxItems": 20,
                "items": {
                    "type": "object",
                    "properties": {
                        "summary": {"type": "string", "description": "Issue summary."},
                        "description": {"type": "string", "description": "Optional issue description."},
                        "fields": {
                            "type": "object",
                            "description": "Custom-field names mapped to value names.",
                            "additionalProperties": {"type": "string"},
                        },
                    },
                    "required": ["summary"],
                },
            },
            "parent": {"type": "string", "description": "Optional readable parent issue ID."},
        },
        "required": ["project", "items"],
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
        name="youtrack_create_issues",
        toolset="youtrack-tools",
        schema=_CREATE_ISSUES_SCHEMA,
        handler=_handle_create_issues,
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
