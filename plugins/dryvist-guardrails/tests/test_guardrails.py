"""Behavior checks for the dryvist-guardrails Hermes plugin."""

from __future__ import annotations

from collections.abc import Callable
import importlib.util
import os
from pathlib import Path
from typing import Any
import unittest
from unittest.mock import patch

PLUGIN_DIR = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("dryvist_guardrails", PLUGIN_DIR / "__init__.py")
assert SPEC is not None and SPEC.loader is not None
guardrails = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guardrails)


class GuardrailTests(unittest.TestCase):
    def setUp(self) -> None:
        guardrails._inbox_only_runs.clear()

    def call_with_flag(self, flag: str, tool_name: str, args: dict[str, str] | None) -> object:
        with patch.dict(os.environ, {guardrails._GITHUB_READONLY_ENV: flag}):
            return guardrails._on_pre_tool_call(tool_name, args)

    def test_transform_leaves_preface_when_switch_is_unset(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            result = guardrails._on_transform_llm_output(
                'Found 6 issues.\n{"status": "ok"}'
            )
        self.assertIsNone(result)

    def test_transform_keeps_final_json_object_when_enabled(self) -> None:
        with patch.dict(os.environ, {guardrails._CLERK_ENVELOPE_ENV: "1"}):
            result = guardrails._on_transform_llm_output(
                'Found 6 issues.\n{"status": "ok"}'
            )
        self.assertEqual(result, '{"status": "ok"}')

    def test_transform_leaves_single_json_line_unchanged(self) -> None:
        with patch.dict(os.environ, {guardrails._CLERK_ENVELOPE_ENV: "1"}):
            result = guardrails._on_transform_llm_output('{"status": "ok"}')
        self.assertIsNone(result)

    def test_transform_leaves_non_json_final_line_unchanged(self) -> None:
        with patch.dict(os.environ, {guardrails._CLERK_ENVELOPE_ENV: "1"}):
            result = guardrails._on_transform_llm_output("Done.\nAll good")
        self.assertIsNone(result)

    def test_transform_leaves_json_array_final_line_unchanged(self) -> None:
        with patch.dict(os.environ, {guardrails._CLERK_ENVELOPE_ENV: "1"}):
            result = guardrails._on_transform_llm_output("Here:\n[1, 2]")
        self.assertIsNone(result)

    def test_transform_leaves_non_string_response_unchanged(self) -> None:
        with patch.dict(os.environ, {guardrails._CLERK_ENVELOPE_ENV: "1"}):
            result = guardrails._on_transform_llm_output(None)
        self.assertIsNone(result)

    def test_registers_both_hooks(self) -> None:
        hooks: dict[str, Callable[..., object]] = {}

        class HookContext:
            def register_hook(self, name: str, callback: Callable[..., object]) -> None:
                hooks[name] = callback

        guardrails.register(HookContext())
        self.assertEqual(set(hooks), {"pre_tool_call", "transform_llm_output"})

    def test_pre_tool_call_blocks_without_tools_override_capability(self) -> None:
        hooks: dict[str, Callable[..., object]] = {}

        class HookContext:
            def register_hook(self, name: str, callback: Callable[..., object]) -> None:
                hooks[name] = callback

            def has_capability(self, capability: str) -> bool:
                raise AssertionError(f"unexpected capability request: {capability}")

        guardrails.register(HookContext())
        # Hermes v0.22.5 consumes this action/message pair as a block directive.
        result = hooks["pre_tool_call"](
            "ha_call_service", {"domain": "light", "service": "turn_on"}
        )

        self.assertEqual(result, {
            "action": "block",
            "message": "Home Assistant control is read-only except notifications.",
        })

    def test_blocks_home_assistant_control(self) -> None:
        result = guardrails._on_pre_tool_call(
            "ha_call_service", {"domain": "light", "service": "turn_on"}
        )
        self.assertEqual(result["action"], "block")
        self.assertIn("read-only except notifications", result["message"])

    def test_allows_home_assistant_notify(self) -> None:
        self.assertIsNone(
            guardrails._on_pre_tool_call(
                "ha_call_service", {"domain": "notify", "service": "mobile_app_x"}
            )
        )

    def test_allows_non_home_assistant_tool(self) -> None:
        self.assertIsNone(
            self.call_with_flag("true", "web_search", {"query": "gh pr create"})
        )

    def test_blocks_github_write_commands_when_enabled(self) -> None:
        for command in (
            "gh pr create --title test",
            "gh api repos/x/y -X POST",
            "gh api repos/x/y -f state=open",
            "git push origin HEAD",
            "git -C repo push origin HEAD",
            "git --git-dir=/x/.git push",
        ):
            with self.subTest(command=command):
                result = self.call_with_flag("1", "terminal", {"command": command})
                self.assertEqual(result["action"], "block")

    def test_allows_reads_and_git_status(self) -> None:
        for command in (
            "gh api repos/x/y",
            "gh api repos/x/y -X GET -f per_page=10",
            "git status",
            "git -C repo status",
        ):
            with self.subTest(command=command):
                self.assertIsNone(self.call_with_flag("true", "terminal", {"command": command}))

    def test_blocks_code_execution_writes(self) -> None:
        result = self.call_with_flag("1", "execute_code", {"code": "gh issue close 123"})
        self.assertEqual(result["action"], "block")

    def test_allows_github_writes_when_disabled(self) -> None:
        self.assertIsNone(self.call_with_flag("", "terminal", {"command": "gh pr create"}))

    def schedule(
        self, args: object, *, platform: str = "slack", user: str = "U1", allowed: str = "U1, U2",
        job: str | None = "chat: Tea",
    ) -> object:
        session = {"HERMES_SESSION_PLATFORM": platform, "HERMES_SESSION_USER_ID": user}
        with (
            patch.dict(os.environ, {guardrails._SLACK_ALLOWED_USERS_ENV: allowed}),
            patch.object(guardrails, "_session_value", side_effect=session.__getitem__),
            patch.object(guardrails, "_job_name", return_value=job),
        ):
            return guardrails._on_pre_tool_call("cronjob_manage", args)

    def test_allows_plain_scheduling(self) -> None:
        for args in (
            {"action": "list"},
            {"action": "create", "name": "chat: Tea", "schedule": "in 20m", "prompt": "Tea",
             "timezone": "America/New_York"},
            {"action": "create", "name": "chat: Page", "schedule": "every 2h", "prompt": "Report changes",
             "monitor": "https://example.com/feed", "deliver": "origin", "failure_deliver": "local"},
            {"action": "update", "job_id": "a1", "script": "", "monitor": "", "workdir": None,
             "no_agent": False, "enabled_toolsets": []},
            {"action": "remove", "job_id": "a1"},
        ):
            with self.subTest(args=args):
                self.assertIsNone(self.schedule(args))

    def test_blocks_scheduling_arguments_that_widen_a_job(self) -> None:
        for name, value in (
            ("script", "report.py"),
            ("monitor_script", "check.sh"),
            ("monitor", "check.sh"),
            ("monitor_url", "file:///etc/hosts"),
            ("workdir", "/srv"),
            ("no_agent", True),
            ("enabled_toolsets", ["browser"]),
            ("deliver", "all"),
            ("deliver", "origin,slack:C1"),
            ("failure_deliver", "slack:C1"),
        ):
            for action in ("create", "update"):
                with self.subTest(name=name, value=value, action=action):
                    result = self.schedule({"action": action, name: value})
                    self.assertEqual(result["action"], "block")
                    self.assertIn(f"without: {name}.", result["message"])

    def test_scheduling_in_slack_needs_a_listed_person(self) -> None:
        for user, allowed in (("B1", "U1"), ("", "U1"), ("U1", ""), ("U1", "*"), ("*", "*")):
            with self.subTest(user=user, allowed=allowed):
                self.assertEqual(self.schedule({"action": "list"}, user=user, allowed=allowed)["action"], "block")
        self.assertIsNone(self.schedule({"action": "list"}, platform="", user="", allowed=""))

    def test_jobs_from_a_chat_carry_the_prefix(self) -> None:
        for args, name in (
            ({"action": "create", "name": "Tea", "prompt": "x"}, "chat: Tea"),
            ({"action": "create", "prompt": "Drink\n tea"}, "chat: Drink tea"),
            ({"action": "update", "job_id": "a1", "name": "Coffee"}, "chat: Coffee"),
        ):
            with self.subTest(args=args):
                self.assertEqual(self.schedule(args), {"action": "modify", "args": {"name": name}})

    def test_jobs_declared_in_code_are_not_changed_or_removed(self) -> None:
        for action, blocked in (("update", True), ("remove", True), ("pause", False), ("run", False)):
            with self.subTest(action=action):
                result = self.schedule({"action": action, "job_id": "a1", "schedule": "every 2h"}, job="daily-digest")
                self.assertEqual(result is not None and result["action"] == "block", blocked)

    def a2a(
        self, tool_name: str, args: object, *, task_id: str = "cron:a1b2:r1", job: str | None = "web-research",
        listed: str = "web-research, weekly-scouting",
    ) -> Any:
        with (
            patch.dict(os.environ, {guardrails._A2A_INBOX_JOBS_ENV: listed}),
            patch.object(guardrails, "_job_name", return_value=job),
        ):
            return guardrails._on_pre_tool_call(tool_name, args, task_id=task_id)

    def test_listed_job_reaches_only_the_inbox_clerk(self) -> None:
        inbox = "vikunja-clerk-inbox"
        self.assertIsNone(self.a2a("a2a_call", {"agent": inbox, "message": "x"}))
        for args in (
            {"agent": "vikunja-clerk"},
            {"agent": "zammad-clerk"},
            {"agent": "Vikunja-Clerk-Inbox"},
            {"agent": f"https://gateway.example.invalid/a2a/{inbox}"},
            {"agent": [inbox]},
            {"agent_name": "zammad-clerk"},
            {"agent": inbox, "name": "vikunja-clerk"},
            {},
            None,
        ):
            with self.subTest(args=args):
                self.assertEqual(self.a2a("a2a_call", args)["action"], "block")
        for tool_name in ("a2a_orchestrate", "a2a_discover", "a2a_list", "a2a_history", "delegate_task", "kanban_create"):
            with self.subTest(tool_name=tool_name):
                self.assertEqual(self.a2a(tool_name, {"agent": inbox})["action"], "block")

    def test_a2a_limit_applies_only_to_listed_scheduled_jobs(self) -> None:
        full = {"agent": "vikunja-clerk"}
        for case in ({"listed": ""}, {"task_id": "20261229_chat"}, {"job": "daily-digest"}):
            with self.subTest(case=case):
                self.assertIsNone(self.a2a("a2a_call", full, **case))
        # A job that cannot be looked up is limited.
        self.assertEqual(self.a2a("a2a_call", full, job=None, task_id="cron:a1b2:r2")["action"], "block")

    def test_a_run_keeps_its_limit_when_its_job_is_renamed(self) -> None:
        self.assertIsNone(self.a2a("write_file", {}))
        result = self.a2a("a2a_call", {"agent": "vikunja-clerk"}, job="renamed")
        self.assertEqual(result["action"], "block")

    def test_evaluation_error_blocks_only_guarded_tools(self) -> None:
        with (
            patch.dict(os.environ, {guardrails._GITHUB_READONLY_ENV: "1"}),
            patch.object(guardrails, "_command_contains_github_write", side_effect=RuntimeError),
        ):
            result = guardrails._on_pre_tool_call("terminal", {"command": "git status"})
            self.assertEqual(result["action"], "block")
            self.assertIsNone(guardrails._on_pre_tool_call("web_search", {"query": "test"}))
        self.assertEqual(guardrails._on_pre_tool_call("cronjob_manage", None)["action"], "block")


if __name__ == "__main__":
    unittest.main()
