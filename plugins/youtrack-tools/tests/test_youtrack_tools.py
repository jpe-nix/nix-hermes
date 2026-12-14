"""Behavior checks for the YouTrack Hermes plugin."""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import unittest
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
    return HTTPError("https://youtrack.example", status, "request failed", headers, None)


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
            ["youtrack_page", "youtrack_set_parent", "youtrack_remove_link"],
        )
        self.assertTrue(all(registration["toolset"] == "youtrack-tools" for registration in registrations))


if __name__ == "__main__":
    unittest.main()
