"""Behavior checks for the youtrack-bulk Hermes plugin."""

from __future__ import annotations

import importlib.util
from io import BytesIO
import json
import logging
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

PLUGIN_DIR = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("youtrack_bulk", PLUGIN_DIR / "__init__.py")
assert SPEC is not None and SPEC.loader is not None
youtrack_bulk = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(youtrack_bulk)

CONFIG = {
    "YOUTRACK_URL": "https://youtrack.example.test",
    "YOUTRACK_TOKEN": "test-youtrack-token",
    "SLACK_BOT_TOKEN": "test-slack-token",
    "YOUTRACK_APPROVALS_CHANNEL": "C123456",
    "YOUTRACK_APPROVER_USER": "U_APPROVER",
}


class FakeResponse:
    def __init__(self, value: object) -> None:
        if isinstance(value, bytes):
            self.body = value
        elif value is None:
            self.body = b""
        else:
            self.body = json.dumps(value).encode("utf-8")

    def __enter__(self) -> FakeResponse:
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def read(self) -> bytes:
        return self.body


class YouTrackBulkTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.env = {
            **CONFIG,
            "YOUTRACK_BULK_STATE_DIR": self.temp_dir.name,
        }
        self.env_patch = patch.dict(os.environ, self.env, clear=True)
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        self.addCleanup(self.temp_dir.cleanup)

    def issue(self, issue_id: str, summary: str, state: str) -> dict[str, object]:
        return {
            "idReadable": issue_id,
            "summary": summary,
            "customFields": [{"name": "State", "value": {"name": state}}],
        }

    def save_batch(self, *, batch_id: str = "0123abcd", **overrides: object) -> dict[str, object]:
        batch: dict[str, object] = {
            "batch_id": batch_id,
            "command": "State: Fixed",
            "ids": ["DEMO-1"],
            "channel": CONFIG["YOUTRACK_APPROVALS_CHANNEL"],
            "ts": "1710000000.000001",
            "created_at": "2026-01-01T00:00:00+00:00",
            "expires_at": "2999-01-01T00:00:00+00:00",
            "applied": False,
        }
        batch.update(overrides)
        youtrack_bulk._write_batch(batch)
        return batch

    def test_preview_refuses_26_issues(self) -> None:
        issues = [self.issue(f"DEMO-{number}", f"Issue {number}", "Open") for number in range(26)]
        with patch.object(youtrack_bulk, "urlopen", return_value=FakeResponse(issues)) as mocked:
            result = youtrack_bulk._preview("State: Fixed", query="project: DEMO")

        self.assertEqual(result, {"ok": False, "error": "too-many", "count": 26})
        request = mocked.call_args.args[0]
        self.assertIn("/api/issues?", request.full_url)
        self.assertIn("$top=26", request.full_url)
        self.assertEqual(mocked.call_args.kwargs["timeout"], 30)

    def test_preview_refuses_delete_without_network_calls(self) -> None:
        with patch.object(youtrack_bulk, "urlopen") as mocked:
            result = youtrack_bulk._preview("Delete issue", ids=["DEMO-1"])

        self.assertEqual(result, {"ok": False, "error": "delete-refused"})
        mocked.assert_not_called()

    def test_preview_accepts_ids_as_json_array_string(self) -> None:
        with patch.object(
            youtrack_bulk,
            "urlopen",
            side_effect=[
                FakeResponse(self.issue("DEMO-1", "Issue", "Open")),
                FakeResponse({"ok": True, "channel": "C123456", "ts": "1710000000.2"}),
            ],
        ) as mocked:
            result = youtrack_bulk._preview("State: Fixed", ids='["DEMO-1"]')

        self.assertTrue(result["ok"])
        self.assertEqual(result["ids"], ["DEMO-1"])
        self.assertEqual(mocked.call_count, 2)

    def test_preview_accepts_comma_and_whitespace_separated_ids_string(self) -> None:
        with patch.object(
            youtrack_bulk,
            "urlopen",
            side_effect=[
                FakeResponse(self.issue("DEMO-1", "One", "Open")),
                FakeResponse(self.issue("DEMO-2", "Two", "Open")),
                FakeResponse({"ok": True, "channel": "C123456", "ts": "1710000000.2"}),
            ],
        ) as mocked:
            result = youtrack_bulk._preview(
                "State: Fixed", ids="DEMO-1, DEMO-2 DEMO-2"
            )

        self.assertTrue(result["ok"])
        self.assertEqual(result["ids"], ["DEMO-1", "DEMO-2"])
        self.assertEqual(mocked.call_count, 3)

    def test_preview_rejects_invalid_key_in_ids_string_without_network_calls(self) -> None:
        with patch.object(youtrack_bulk, "urlopen") as mocked:
            result = youtrack_bulk._preview("State: Fixed", ids="DEMO-1, not-an-issue")

        self.assertEqual(result, {"ok": False, "error": "invalid-id"})
        mocked.assert_not_called()

    def test_preview_rejects_empty_json_ids_string_without_network_calls(self) -> None:
        with patch.object(youtrack_bulk, "urlopen") as mocked:
            result = youtrack_bulk._preview("State: Fixed", ids="[]")

        self.assertEqual(result, {"ok": False, "error": "invalid-id"})
        mocked.assert_not_called()

    def test_preview_refuses_26_ids_in_string_without_network_calls(self) -> None:
        ids = ", ".join(f"DEMO-{number}" for number in range(1, 27))
        with patch.object(youtrack_bulk, "urlopen") as mocked:
            result = youtrack_bulk._preview("State: Fixed", ids=ids)

        self.assertEqual(result, {"ok": False, "error": "too-many", "count": 26})
        mocked.assert_not_called()

    def test_preview_http_error_returns_status_and_logs_safe_warning(self) -> None:
        error = HTTPError(
            "https://youtrack.example.test/api/issues/DEMO-1?fields=private",
            401,
            "unauthorized",
            {},
            BytesIO(b"private response body"),
        )
        with (
            patch.object(youtrack_bulk, "urlopen", side_effect=error),
            self.assertLogs(youtrack_bulk.__name__, level="WARNING") as captured,
        ):
            result = youtrack_bulk._preview("State: Fixed", ids=["DEMO-1"])

        self.assertEqual(
            result,
            {"ok": False, "error": "upstream-error", "http_status": 401},
        )
        self.assertEqual(len(captured.records), 1)
        message = captured.records[0].getMessage()
        self.assertIn("HTTPError", message)
        self.assertIn("http_status=401", message)
        self.assertIn("path=/api/issues/DEMO-1", message)
        self.assertNotIn("?", message)
        self.assertNotIn(CONFIG["YOUTRACK_TOKEN"], message)
        self.assertNotIn("private response body", message)

    def test_preview_posts_header_and_linked_issue_lines_and_writes_batch(self) -> None:
        issues = [
            self.issue("DEMO-1", "One & <two>", "Open"),
            self.issue("DEMO-2", "Another issue", "In Progress"),
        ]
        with patch.object(
            youtrack_bulk,
            "urlopen",
            side_effect=[FakeResponse(issues), FakeResponse({"ok": True, "channel": "C123456", "ts": "1710000000.2"})],
        ) as mocked:
            result = youtrack_bulk._preview("State: Fixed", query="project: DEMO")

        self.assertTrue(result["ok"])
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["ids"], ["DEMO-1", "DEMO-2"])
        self.assertEqual(result["card_ts"], "1710000000.2")
        self.assertEqual(mocked.call_count, 2)
        slack_request = mocked.call_args_list[1].args[0]
        slack_payload = json.loads(slack_request.data)
        lines = slack_payload["text"].splitlines()
        self.assertEqual(len(lines), 4)
        self.assertTrue(
            lines[0].startswith("<https://youtrack.example.test/issues?q=")
        )
        self.assertIn(f"|2 issues> · `State: Fixed` · Batch {result['batch_id']}", lines[0])
        self.assertIn("issue%20id%3A%20DEMO-1%2CDEMO-2", lines[0])
        self.assertEqual(
            lines[1],
            "<https://youtrack.example.test/issue/DEMO-1|DEMO-1> "
            "One &amp; &lt;two&gt; · Open → State: Fixed",
        )
        self.assertEqual(
            lines[2],
            "<https://youtrack.example.test/issue/DEMO-2|DEMO-2> "
            "Another issue · In Progress → State: Fixed",
        )
        self.assertRegex(lines[3], r"^React ✅ to apply · expires \d\d:\d\d ET$")

        saved = youtrack_bulk._read_batch(result["batch_id"])
        self.assertIsNotNone(saved)
        assert saved is not None
        self.assertEqual(
            {key: saved[key] for key in ("batch_id", "command", "ids", "channel", "ts", "applied")},
            {
                "batch_id": result["batch_id"],
                "command": "State: Fixed",
                "ids": ["DEMO-1", "DEMO-2"],
                "channel": "C123456",
                "ts": "1710000000.2",
                "applied": False,
            },
        )
        self.assertIn("created_at", saved)
        self.assertIn("expires_at", saved)

    def test_preview_caps_25_issue_card_at_eight_lines_and_400_visible_characters(self) -> None:
        issues = [
            self.issue(f"DEMO-{number}", "Issue", "Open") for number in range(1, 26)
        ]
        with patch.object(
            youtrack_bulk,
            "urlopen",
            side_effect=[
                FakeResponse(issues),
                FakeResponse({"ok": True, "channel": "C123456", "ts": "1710000000.2"}),
            ],
        ) as mocked:
            result = youtrack_bulk._preview("State: Fixed", query="project: DEMO")

        self.assertTrue(result["ok"])
        slack_request = mocked.call_args_list[1].args[0]
        text = json.loads(slack_request.data)["text"]
        lines = text.splitlines()
        self.assertEqual(len(lines), 8)
        self.assertEqual(lines[6], "…and 20 more")
        self.assertLessEqual(youtrack_bulk._slack_visible_length(text), 400)

    def test_preview_cuts_a_long_command_on_the_card_and_keeps_it_in_the_batch(self) -> None:
        issues = [self.issue(f"DEMO-{number}", "Issue", "Open") for number in range(1, 26)]
        command = "tag " + "x" * 300
        with patch.object(
            youtrack_bulk,
            "urlopen",
            side_effect=[
                FakeResponse(issues),
                FakeResponse({"ok": True, "channel": "C123456", "ts": "1710000000.2"}),
            ],
        ) as mocked:
            result = youtrack_bulk._preview(command, query="project: DEMO")

        self.assertTrue(result["ok"])
        text = json.loads(mocked.call_args_list[1].args[0].data)["text"]
        self.assertLessEqual(youtrack_bulk._slack_visible_length(text), 400)
        self.assertNotIn("x" * 60, text)
        self.assertEqual(youtrack_bulk._read_batch(result["batch_id"])["command"], command)

    def test_hook_blocks_without_approval_reaction(self) -> None:
        self.save_batch()
        with patch.object(
            youtrack_bulk, "_slack_call", return_value={"ok": True, "message": {"reactions": []}}
        ) as mocked:
            result = youtrack_bulk._on_pre_tool_call(
                "youtrack_bulk_apply", {"batch_id": "0123abcd"}
            )

        self.assertEqual(result["action"], "block")
        self.assertIn("not approved yet", result["message"])
        self.assertIn("react ✅", result["message"])
        mocked.assert_called_once_with(
            "test-slack-token",
            "reactions.get",
            query={"channel": "C123456", "timestamp": "1710000000.000001", "full": "true"},
        )

    def test_hook_blocks_reaction_from_another_user(self) -> None:
        self.save_batch()
        with patch.object(
            youtrack_bulk,
            "_slack_call",
            return_value={
                "ok": True,
                "message": {
                    "reactions": [{"name": "white_check_mark", "users": ["U_OTHER"]}]
                },
            },
        ):
            result = youtrack_bulk._on_pre_tool_call(
                "youtrack_bulk_apply", {"batch_id": "0123abcd"}
            )

        self.assertEqual(result["action"], "block")

    def test_hook_blocks_slack_errors(self) -> None:
        self.save_batch()
        with patch.object(youtrack_bulk, "_slack_call", side_effect=TimeoutError):
            result = youtrack_bulk._on_pre_tool_call(
                "youtrack_bulk_apply", {"batch_id": "0123abcd"}
            )

        self.assertEqual(result["action"], "block")
        self.assertIn("not approved yet", result["message"])

    def test_hook_allows_approver_check_reaction(self) -> None:
        self.save_batch()
        with patch.object(
            youtrack_bulk,
            "_slack_call",
            return_value={
                "ok": True,
                "message": {
                    "reactions": [
                        {"name": "white_check_mark", "users": ["U_OTHER", "U_APPROVER"]}
                    ]
                },
            },
        ):
            result = youtrack_bulk._on_pre_tool_call(
                "youtrack_bulk_apply", {"batch_id": "0123abcd"}
            )

        self.assertIsNone(result)

    def test_apply_directly_blocks_without_approval_and_skips_command_request(self) -> None:
        self.save_batch()
        with (
            patch.object(
                youtrack_bulk,
                "_slack_call",
                return_value={"ok": True, "message": {"reactions": []}},
            ),
            patch.object(youtrack_bulk, "urlopen") as mocked_youtrack,
        ):
            result = youtrack_bulk._apply("0123abcd")

        self.assertEqual(result["error"], "not-approved")
        self.assertIn("not approved yet", result["message"])
        mocked_youtrack.assert_not_called()

    def test_apply_directly_rejects_reaction_from_another_user(self) -> None:
        self.save_batch()
        with (
            patch.object(
                youtrack_bulk,
                "_slack_call",
                return_value={
                    "ok": True,
                    "message": {
                        "reactions": [{"name": "white_check_mark", "users": ["U_OTHER"]}]
                    },
                },
            ),
            patch.object(youtrack_bulk, "urlopen") as mocked_youtrack,
        ):
            result = youtrack_bulk._apply("0123abcd")

        self.assertEqual(result["error"], "not-approved")
        mocked_youtrack.assert_not_called()

    def test_apply_directly_blocks_when_slack_check_fails(self) -> None:
        self.save_batch()
        with (
            patch.object(youtrack_bulk, "_slack_call", side_effect=TimeoutError),
            patch.object(youtrack_bulk, "urlopen") as mocked_youtrack,
        ):
            result = youtrack_bulk._apply("0123abcd")

        self.assertEqual(result["error"], "not-approved")
        mocked_youtrack.assert_not_called()

    def test_apply_directly_blocks_when_approval_config_or_metadata_is_missing(self) -> None:
        cases = (
            ({"YOUTRACK_APPROVER_USER": ""}, {}),
            ({}, {"channel": "C_WRONG"}),
            ({}, {"ts": ""}),
        )
        for env_overrides, batch_overrides in cases:
            with self.subTest(env_overrides=env_overrides, batch_overrides=batch_overrides):
                self.save_batch(**batch_overrides)
                with (
                    patch.dict(os.environ, env_overrides),
                    patch.object(youtrack_bulk, "_slack_call") as mocked_slack,
                    patch.object(youtrack_bulk, "urlopen") as mocked_youtrack,
                ):
                    result = youtrack_bulk._apply("0123abcd")

                self.assertEqual(result["error"], "not-approved")
                mocked_slack.assert_not_called()
                mocked_youtrack.assert_not_called()

    def test_hook_blocks_unknown_and_expired_batches(self) -> None:
        unknown = youtrack_bulk._on_pre_tool_call(
            "youtrack_bulk_apply", {"batch_id": "fedcba98"}
        )
        self.assertEqual(unknown["action"], "block")
        self.save_batch(expires_at="2000-01-01T00:00:00+00:00")
        expired = youtrack_bulk._on_pre_tool_call(
            "youtrack_bulk_apply", {"batch_id": "0123abcd"}
        )
        self.assertEqual(expired["action"], "block")

    def test_apply_refuses_expired_and_already_applied_batches(self) -> None:
        self.save_batch(expires_at="2000-01-01T00:00:00+00:00")
        expired = youtrack_bulk._apply("0123abcd")
        self.assertEqual(expired, {"ok": False, "error": "expired"})

        self.save_batch(applied=True)
        applied = youtrack_bulk._apply("0123abcd")
        self.assertEqual(applied, {"ok": False, "error": "already-applied"})

    def test_apply_posts_threaded_readback(self) -> None:
        self.save_batch()
        issue = self.issue("DEMO-1", "Fixed & verified", "Fixed")
        with (
            patch.object(
                youtrack_bulk,
                "urlopen",
                side_effect=[FakeResponse(None), FakeResponse(issue)],
            ) as mocked,
            patch.object(
                youtrack_bulk,
                "_slack_call",
                side_effect=[
                    {
                        "ok": True,
                        "message": {
                            "reactions": [
                                {"name": "white_check_mark", "users": ["U_APPROVER"]}
                            ]
                        },
                    },
                    {"ok": True, "ts": "1710000001.2"},
                ],
            ) as mocked_slack,
        ):
            result = youtrack_bulk._apply("0123abcd")

        self.assertEqual(
            result,
            {
                "ok": True,
                "batch_id": "0123abcd",
                "items": [{"id": "DEMO-1", "summary": "Fixed & verified", "state": "Fixed"}],
            },
        )
        self.assertEqual(mocked.call_count, 2)
        self.assertEqual(mocked_slack.call_count, 2)
        command_request = mocked.call_args_list[0].args[0]
        self.assertEqual(command_request.full_url, "https://youtrack.example.test/api/commands")
        self.assertEqual(
            json.loads(command_request.data),
            {"query": "State: Fixed", "issues": [{"idReadable": "DEMO-1"}]},
        )
        slack_payload = mocked_slack.call_args_list[1].args[2]
        self.assertEqual(slack_payload["thread_ts"], "1710000000.000001")
        self.assertEqual(
            slack_payload["text"],
            "• <https://youtrack.example.test/issue/DEMO-1|DEMO-1> Fixed &amp; verified · Fixed",
        )
        saved = youtrack_bulk._read_batch("0123abcd")
        self.assertIsNotNone(saved)
        self.assertTrue(saved["applied"])

    def test_missing_configuration_returns_not_configured(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            result = youtrack_bulk._preview("State: Fixed", ids=["DEMO-1"])
        self.assertEqual(result, {"ok": False, "error": "not-configured"})

    def test_reads_configuration_from_the_hermes_secret_scope(self) -> None:
        scope = types.ModuleType("agent.secret_scope")
        parent = types.ModuleType("agent")
        parent.secret_scope = scope
        scope.get_secret = lambda name, default=None: CONFIG.get(name, default)
        with (
            patch.dict(os.environ, {}, clear=True),
            patch.dict(sys.modules, {"agent": parent, "agent.secret_scope": scope}),
        ):
            config = youtrack_bulk._config()
        self.assertEqual(config, {**CONFIG, "YOUTRACK_URL": "https://youtrack.example.test"})

    def test_registers_tools_and_pre_tool_call_hook(self) -> None:
        tools: dict[str, object] = {}
        hooks: dict[str, object] = {}

        class HookContext:
            def register_tool(self, **kwargs: object) -> None:
                tools[str(kwargs["name"])] = kwargs

            def register_hook(self, name: str, callback: object) -> None:
                hooks[name] = callback

        youtrack_bulk.register(HookContext())
        self.assertEqual(set(tools), {"youtrack_bulk_preview", "youtrack_bulk_apply"})
        self.assertEqual(set(hooks), {"pre_tool_call"})
        preview_schema = tools["youtrack_bulk_preview"]["schema"]
        ids_schema = preview_schema["properties"]["ids"]
        self.assertEqual(
            ids_schema["anyOf"],
            [
                {"type": "array", "items": {"type": "string"}},
                {"type": "string"},
            ],
        )
        self.assertEqual(
            ids_schema["description"],
            "Array of readable issue keys; use this or query; a comma-separated string is also accepted.",
        )


if __name__ == "__main__":
    unittest.main()
