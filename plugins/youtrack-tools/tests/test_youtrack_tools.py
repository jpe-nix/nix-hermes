"""Behavior checks for the YouTrack Hermes plugin."""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import types
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse

PLUGIN_DIR = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("youtrack_tools", PLUGIN_DIR / "__init__.py")
assert SPEC is not None and SPEC.loader is not None
youtrack = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(youtrack)

_ENV = {"YOUTRACK_URL": "https://youtrack.example", "YOUTRACK_TOKEN": "test-token"}


class _Response:
    def __init__(self, value: object) -> None:
        self.body = json.dumps(value).encode("utf-8")

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *args: object) -> None:
        del args

    def read(self) -> bytes:
        return self.body


def _http_error(status: int, retry_after: str | None = None) -> HTTPError:
    headers = {"Retry-After": retry_after} if retry_after is not None else {}
    return HTTPError("https://youtrack.example", status, "request failed", headers, BytesIO())


def _projects_response() -> _Response:
    return _Response([{"id": "0-1", "shortName": "PRJ"}])


def _project_fields_response() -> _Response:
    return _Response(
        [
            {
                "id": "0-2",
                "$type": "EnumProjectCustomField",
                "field": {"name": "Type", "fieldType": {"isMultiValue": False}},
                "bundle": {"values": [{"name": "Task"}, {"name": "Bug"}]},
            }
        ]
    )


class YouTrackTests(unittest.TestCase):
    def test_request_retries_rate_limit_and_honours_capped_retry_after(self) -> None:
        responses = [_http_error(429, "45"), _Response([])]
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen", side_effect=responses) as urlopen_mock,
            patch.object(youtrack.time, "sleep") as sleep_mock,
        ):
            result = youtrack.youtrack_page("project: PRJ")

        self.assertEqual(result["ok"], True)
        self.assertEqual(urlopen_mock.call_count, 2)
        sleep_mock.assert_called_once_with(30)

    def test_request_stops_after_four_server_errors(self) -> None:
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen", side_effect=[_http_error(503) for _ in range(4)]) as urlopen_mock,
            patch.object(youtrack.time, "sleep") as sleep_mock,
        ):
            result = youtrack.youtrack_page("project: PRJ")

        self.assertEqual(result, {"ok": False, "error": "request-failed"})
        self.assertEqual(urlopen_mock.call_count, 4)
        self.assertEqual([call.args[0] for call in sleep_mock.call_args_list], [2, 4, 8])

    def test_request_does_not_retry_other_client_errors(self) -> None:
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen", side_effect=_http_error(400)) as urlopen_mock,
            patch.object(youtrack.time, "sleep") as sleep_mock,
        ):
            result = youtrack.youtrack_page("project: PRJ")

        self.assertEqual(result, {"ok": False, "error": "request-failed"})
        urlopen_mock.assert_called_once()
        sleep_mock.assert_not_called()

    def test_request_does_not_retry_post_after_server_error(self) -> None:
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen", side_effect=_http_error(503)) as urlopen_mock,
            patch.object(youtrack.time, "sleep") as sleep_mock,
        ):
            with self.assertRaises(youtrack._RequestError):
                youtrack._request("POST", "/api/issues", payload={"summary": "A task"})

        urlopen_mock.assert_called_once()
        self.assertEqual(urlopen_mock.call_args.args[0].get_method(), "POST")
        sleep_mock.assert_not_called()

    def test_request_retries_post_after_rate_limit(self) -> None:
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen", side_effect=[_http_error(429), _Response({"idReadable": "PRJ-1"})]) as urlopen_mock,
            patch.object(youtrack.time, "sleep") as sleep_mock,
        ):
            result = youtrack._request("POST", "/api/issues", payload={"summary": "A task"})

        self.assertEqual(result, {"idReadable": "PRJ-1"})
        self.assertEqual(urlopen_mock.call_count, 2)
        self.assertTrue(all(call.args[0].get_method() == "POST" for call in urlopen_mock.call_args_list))
        sleep_mock.assert_called_once_with(2)

    def test_page_builds_url_and_maps_custom_fields(self) -> None:
        response = [
            {
                "idReadable": "ABC-1",
                "summary": "A task",
                "created": 1712345678000,
                "links": [],
                "customFields": [
                    {"name": "State", "value": {"name": "Open"}},
                    {"name": "Type", "value": {"name": "Bug"}},
                    {"name": "Priority", "value": {"name": "Major"}},
                    {"name": "Assignee", "value": {"login": "alice"}},
                ],
            }
        ]
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen", return_value=_Response(response)) as urlopen_mock,
        ):
            result = youtrack.youtrack_page("project: ABC & State: Open", 50)

        request = urlopen_mock.call_args.args[0]
        self.assertEqual(request.full_url.split("?", 1)[0], "https://youtrack.example/api/issues")
        params = parse_qs(urlparse(request.full_url).query)
        self.assertEqual(params["query"], ["project: ABC & State: Open"])
        self.assertEqual(params["$skip"], ["50"])
        self.assertEqual(params["$top"], ["50"])
        self.assertEqual(
            params["fields"],
            [
                "idReadable,summary,created,links(direction,linkType(name),issues(idReadable)),"
                "customFields(name,value(name,login,text))"
            ],
        )
        self.assertEqual(request.get_header("Authorization"), "Bearer test-token")
        self.assertEqual(urlopen_mock.call_args.kwargs["timeout"], 30)
        self.assertEqual(
            result,
            {
                "ok": True,
                "items": [
                    {
                        "id": "ABC-1",
                        "summary": "A task",
                        "parent": None,
                        "created": 1712345678000,
                        "state": "Open",
                        "type": "Bug",
                        "priority": "Major",
                        "assignee": "alice",
                    }
                ],
                "next_cursor": None,
            },
        )

    def test_page_reads_parent_from_inward_subtask_link(self) -> None:
        response = [
            {
                "idReadable": "PRJ-3",
                "summary": "Child task",
                "created": 1712345678000,
                "links": [
                    {
                        "direction": "INWARD",
                        "linkType": {"name": "Subtask"},
                        "issues": [{"idReadable": "PRJ-2"}],
                    }
                ],
                "customFields": [],
            }
        ]
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen", return_value=_Response(response)) as urlopen_mock,
        ):
            result = youtrack.youtrack_page("project: PRJ")

        self.assertEqual(result["items"][0]["parent"], "PRJ-2")
        self.assertEqual(result["items"][0]["created"], 1712345678000)
        urlopen_mock.assert_called_once()

    def test_page_returns_next_cursor_for_a_full_page(self) -> None:
        response = [{"idReadable": f"PRJ-{index}", "customFields": []} for index in range(50)]
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen", return_value=_Response(response)),
        ):
            result = youtrack.youtrack_page("project: PRJ", 100)

        self.assertEqual(result["next_cursor"], 150)
        self.assertEqual(len(result["items"]), 50)

    def test_create_issues_creates_three_server_keyed_issues_and_reads_them_back(self) -> None:
        readback = [
            {"idReadable": f"PRJ-{index}", "summary": summary, "created": 1_000_001, "links": []}
            for index, summary in enumerate(("First", "Second", "Third"), start=1)
        ]
        responses = [
            _projects_response(),
            _project_fields_response(),
            _Response([]),
            _Response([]),
            _Response([]),
            _Response({"idReadable": "PRJ-1"}),
            _Response({"idReadable": "PRJ-2"}),
            _Response({"idReadable": "PRJ-3"}),
            _Response(readback),
        ]
        items = [
            {"summary": "First", "description": "First description", "fields": {"Type": "Task"}},
            {"summary": "Second", "fields": {"Type": "Bug"}},
            {"summary": "Third"},
        ]
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack.time, "time", return_value=1_000),
            patch.object(youtrack, "urlopen", side_effect=responses) as urlopen_mock,
        ):
            result = youtrack.youtrack_create_issues("PRJ", items)

        self.assertEqual(
            result,
            {
                "ok": True,
                "items": [
                    {"id": "PRJ-1", "summary": "First", "status": "created", "parent": None},
                    {"id": "PRJ-2", "summary": "Second", "status": "created", "parent": None},
                    {"id": "PRJ-3", "summary": "Third", "status": "created", "parent": None},
                ],
                "created": 3,
                "existing": 0,
            },
        )
        requests = [call.args[0] for call in urlopen_mock.call_args_list]
        create_requests = [request for request in requests if request.method == "POST"]
        self.assertEqual(len(create_requests), 3)
        self.assertEqual(
            json.loads(create_requests[0].data),
            {
                "project": {"id": "0-1"},
                "summary": "First",
                "customFields": [
                    {"name": "Type", "$type": "SingleEnumIssueCustomField", "value": {"name": "Task"}}
                ],
                "description": "First description",
            },
        )
        self.assertEqual(requests[-1].method, "GET")
        self.assertEqual(urlopen_mock.call_count, 9)

    def test_create_issues_reports_existing_exact_summary_without_creating(self) -> None:
        with (
            patch.dict(os.environ, _ENV),
            patch.object(
                youtrack,
                "urlopen",
                side_effect=[
                    _projects_response(),
                    _project_fields_response(),
                    _Response([{"idReadable": "PRJ-9", "summary": "Same summary"}]),
                ],
            ) as urlopen_mock,
        ):
            result = youtrack.youtrack_create_issues("PRJ", [{"summary": "Same summary"}])

        self.assertEqual(
            result,
            {
                "ok": True,
                "items": [{"id": "PRJ-9", "summary": "Same summary", "status": "exists"}],
                "created": 0,
                "existing": 1,
            },
        )
        self.assertEqual(urlopen_mock.call_count, 3)
        self.assertTrue(all(call.args[0].method == "GET" for call in urlopen_mock.call_args_list))

    def test_create_issues_rejects_unknown_field_value_before_creation(self) -> None:
        with (
            patch.dict(os.environ, _ENV),
            patch.object(
                youtrack,
                "urlopen",
                side_effect=[_projects_response(), _project_fields_response()],
            ) as urlopen_mock,
        ):
            result = youtrack.youtrack_create_issues(
                "PRJ", [{"summary": "Bad value", "fields": {"Type": "Not a type"}}]
            )

        self.assertEqual(
            result,
            {
                "ok": False,
                "error": "invalid-field",
                "problems": [{"field": "Type", "value": "Not a type", "allowed": ["Task", "Bug"]}],
            },
        )
        self.assertEqual(urlopen_mock.call_count, 2)

    def test_create_issues_rejects_more_than_twenty_items_without_http(self) -> None:
        items = [{"summary": f"Issue {index}"} for index in range(21)]
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen") as urlopen_mock,
        ):
            result = youtrack.youtrack_create_issues("PRJ", items)

        self.assertEqual(
            result,
            {
                "ok": False,
                "error": "too-many",
                "count": 21,
                "message": "Split the request into groups of at most 20, such as one epic or one type each.",
            },
        )
        urlopen_mock.assert_not_called()

    def test_create_issues_fails_when_server_response_has_no_readable_key(self) -> None:
        with (
            patch.dict(os.environ, _ENV),
            patch.object(
                youtrack,
                "urlopen",
                side_effect=[
                    _projects_response(),
                    _project_fields_response(),
                    _Response([]),
                    _Response({"id": "internal-id"}),
                ],
            ) as urlopen_mock,
        ):
            result = youtrack.youtrack_create_issues("PRJ", [{"summary": "No key"}])

        self.assertEqual(
            result,
            {"ok": False, "error": "request-failed", "items": [], "created": 0, "existing": 0},
        )
        self.assertEqual(urlopen_mock.call_count, 4)

    def test_create_issues_does_not_report_ok_when_readback_is_older_than_call(self) -> None:
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack.time, "time", return_value=1_000),
            patch.object(
                youtrack,
                "urlopen",
                side_effect=[
                    _projects_response(),
                    _project_fields_response(),
                    _Response([]),
                    _Response({"idReadable": "PRJ-1"}),
                    _Response(
                        [{"idReadable": "PRJ-1", "summary": "Old", "created": 999_999, "links": []}]
                    ),
                ],
            ),
        ):
            result = youtrack.youtrack_create_issues("PRJ", [{"summary": "Old"}])

        self.assertEqual(result["ok"], False)
        self.assertEqual(result["error"], "readback-mismatch")
        self.assertEqual(result["items"][0]["status"], "mismatch")

    def test_create_issues_sets_parent_for_all_created_issues_in_one_command(self) -> None:
        readback = [
            {
                "idReadable": f"PRJ-{index}",
                "summary": summary,
                "created": 1_000_001,
                "links": [
                    {
                        "direction": "INWARD",
                        "linkType": {"name": "Subtask"},
                        "issues": [{"idReadable": "PRJ-90"}],
                    }
                ],
            }
            for index, summary in enumerate(("First", "Second"), start=1)
        ]
        responses = [
            _projects_response(),
            _project_fields_response(),
            _Response([]),
            _Response([]),
            _Response({"idReadable": "PRJ-1"}),
            _Response({"idReadable": "PRJ-2"}),
            _Response({}),
            _Response(readback),
        ]
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack.time, "time", return_value=1_000),
            patch.object(youtrack, "urlopen", side_effect=responses) as urlopen_mock,
        ):
            result = youtrack.youtrack_create_issues(
                "PRJ", [{"summary": "First"}, {"summary": "Second"}], parent="PRJ-90"
            )

        command_requests = [
            call.args[0]
            for call in urlopen_mock.call_args_list
            if call.args[0].full_url.endswith("/api/commands")
        ]
        self.assertEqual(len(command_requests), 1)
        self.assertEqual(
            json.loads(command_requests[0].data),
            {
                "query": "subtask of PRJ-90",
                "issues": [{"idReadable": "PRJ-1"}, {"idReadable": "PRJ-2"}],
            },
        )
        self.assertEqual([row["parent"] for row in result["items"]], ["PRJ-90", "PRJ-90"])

    def test_create_issues_returns_rows_completed_before_a_later_create_failure(self) -> None:
        readback = [{"idReadable": "PRJ-1", "summary": "First", "created": 1_000_001, "links": []}]
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack.time, "time", return_value=1_000),
            patch.object(
                youtrack,
                "urlopen",
                side_effect=[
                    _projects_response(),
                    _project_fields_response(),
                    _Response([]),
                    _Response([]),
                    _Response({"idReadable": "PRJ-1"}),
                    _http_error(400),
                    _Response(readback),
                ],
            ),
        ):
            result = youtrack.youtrack_create_issues("PRJ", [{"summary": "First"}, {"summary": "Second"}])

        self.assertEqual(result["ok"], False)
        self.assertEqual(result["error"], "request-failed")
        self.assertEqual(result["created"], 1)
        self.assertEqual(result["items"], [{"id": "PRJ-1", "summary": "First", "status": "created", "parent": None}])

    def test_set_parent_sends_command_and_reads_parent_back(self) -> None:
        responses = [
            _Response([]),
            _Response({}),
            _Response(
                [
                    {
                        "direction": "INWARD",
                        "linkType": {"name": "Subtask"},
                        "issues": [{"idReadable": "PRJ-2"}],
                    }
                ]
            ),
        ]
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen", side_effect=responses) as urlopen_mock,
        ):
            result = youtrack.youtrack_set_parent("PRJ-1", "PRJ-2")

        command_request = urlopen_mock.call_args_list[1].args[0]
        self.assertEqual(command_request.method, "POST")
        self.assertEqual(
            json.loads(command_request.data),
            {"query": "subtask of PRJ-2", "issues": [{"idReadable": "PRJ-1"}]},
        )
        self.assertEqual(result, {"ok": True, "child": "PRJ-1", "parent": "PRJ-2"})

    def test_set_parent_refuses_cycle_found_through_ancestors(self) -> None:
        ancestor_links = [
            {
                "direction": "INWARD",
                "linkType": {"name": "Subtask"},
                "issues": [{"idReadable": "PRJ-1"}],
            }
        ]
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen", return_value=_Response(ancestor_links)) as urlopen_mock,
        ):
            result = youtrack.youtrack_set_parent("PRJ-1", "PRJ-2")

        self.assertEqual(result, {"ok": False, "error": "cycle"})
        self.assertEqual(urlopen_mock.call_count, 1)

    def test_remove_link_refuses_unknown_phrase_before_http(self) -> None:
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen") as urlopen_mock,
        ):
            result = youtrack.youtrack_remove_link("PRJ-1", "is parent of", "PRJ-2")

        self.assertEqual(result, {"ok": False, "error": "unknown-link"})
        urlopen_mock.assert_not_called()

    def test_bad_ids_are_refused_before_http(self) -> None:
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen") as urlopen_mock,
        ):
            parent_result = youtrack.youtrack_set_parent("bad-id", "PRJ-2")
            link_result = youtrack.youtrack_remove_link("PRJ-1", "relates to", "bad-id")

        self.assertEqual(parent_result, {"ok": False, "error": "bad-id"})
        self.assertEqual(link_result, {"ok": False, "error": "bad-id"})
        urlopen_mock.assert_not_called()

    def test_missing_configuration_returns_not_configured(self) -> None:
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.object(youtrack, "urlopen") as urlopen_mock,
        ):
            results = (
                youtrack.youtrack_page("project: PRJ"),
                youtrack.youtrack_set_parent("PRJ-1", "PRJ-2"),
                youtrack.youtrack_remove_link("PRJ-1", "relates to", "PRJ-2"),
            )

        self.assertEqual(results, ({"ok": False, "error": "not-configured"},) * 3)
        urlopen_mock.assert_not_called()

    def test_reads_configuration_from_the_hermes_secret_scope(self) -> None:
        scope = types.ModuleType("agent.secret_scope")
        parent = types.ModuleType("agent")
        parent.secret_scope = scope
        scope.get_secret = lambda name, default=None: _ENV.get(name, default)
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.dict(sys.modules, {"agent": parent, "agent.secret_scope": scope}),
        ):
            self.assertTrue(youtrack._configured())

    def test_set_parent_reports_readback_mismatch(self) -> None:
        responses = [
            _Response([]),
            _Response({}),
            _Response(
                [
                    {
                        "direction": "INWARD",
                        "linkType": {"name": "Subtask"},
                        "issues": [{"idReadable": "PRJ-3"}],
                    }
                ]
            ),
        ]
        with (
            patch.dict(os.environ, _ENV),
            patch.object(youtrack, "urlopen", side_effect=responses),
        ):
            result = youtrack.youtrack_set_parent("PRJ-1", "PRJ-2")

        self.assertEqual(
            result,
            {"ok": False, "error": "readback-mismatch", "parent": "PRJ-3"},
        )

    def test_registers_all_three_tools(self) -> None:
        registrations: list[dict[str, object]] = []

        class PluginContext:
            def register_tool(self, **kwargs: object) -> None:
                registrations.append(kwargs)

        youtrack.register(PluginContext())
        self.assertEqual(
            [registration["name"] for registration in registrations],
            ["youtrack_page", "youtrack_create_issues", "youtrack_set_parent", "youtrack_remove_link"],
        )
        self.assertTrue(all(registration["toolset"] == "youtrack-tools" for registration in registrations))
        create_schema = registrations[1]["schema"]
        self.assertEqual(create_schema["description"], "Create and verify a batch of YouTrack issues.")
        self.assertEqual(create_schema["parameters"]["properties"]["items"]["maxItems"], 20)


if __name__ == "__main__":
    unittest.main()
