"""Behavior checks for the clerk envelope guard Hermes plugin."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import unittest
from typing import Any

PLUGIN_DIR = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "clerk_envelope_guard", PLUGIN_DIR / "__init__.py"
)
assert SPEC is not None and SPEC.loader is not None
clerk_envelope_guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(clerk_envelope_guard)

_VALID_ENVELOPE = {
    "status": "ok",
    "outcome": "read completed",
    "ids": [],
    "items": [],
    "readback": None,
    "error": None,
}


_TASK_LIST = '{"result": "{\\"items\\":[{\\"id\\":11854,\\"title\\":\\"Import photos\\"}]}"}'


class ClerkEnvelopeGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        clerk_envelope_guard._turns.clear()
        clerk_envelope_guard._on_pre_llm_call(user_message="a request", is_first_turn=False)
    def test_valid_envelope_is_not_transformed(self) -> None:
        response = f"  {json.dumps(_VALID_ENVELOPE)}  \n"

        self.assertIsNone(clerk_envelope_guard._on_transform_llm_output(response))

    def test_fenced_valid_envelope_is_not_transformed(self) -> None:
        response = f"  ```json\n{json.dumps(_VALID_ENVELOPE)}\n```  "

        self.assertIsNone(clerk_envelope_guard._on_transform_llm_output(response))

    def test_prose_followed_by_valid_envelope_salvages_last_line(self) -> None:
        envelope_line = json.dumps(_VALID_ENVELOPE)

        self.assertEqual(
            clerk_envelope_guard._on_transform_llm_output(
                f"some prose\n{envelope_line}"
            ),
            envelope_line,
        )

    def test_empty_reply_is_not_transformed(self) -> None:
        self.assertIsNone(clerk_envelope_guard._on_transform_llm_output(""))

    def test_non_string_reply_is_not_transformed(self) -> None:
        self.assertIsNone(clerk_envelope_guard._on_transform_llm_output(None))

    def test_error_object_with_string_fields_is_valid_for_error_status(self) -> None:
        envelope = {
            **_VALID_ENVELOPE,
            "status": "error",
            "error": {"code": "not_found", "message": "Missing"},
        }
        response = json.dumps(envelope)

        self.assertIsNone(clerk_envelope_guard._on_transform_llm_output(response))

    def test_ok_status_with_error_object_becomes_agent_stopped(self) -> None:
        envelope = {
            **_VALID_ENVELOPE,
            "error": {"code": "not_found", "message": "Missing"},
        }

        self.assertEqual(
            self._error_code_for(json.dumps(envelope)), "agent_stopped"
        )

    def test_failure_status_without_error_object_becomes_agent_stopped(self) -> None:
        for status in ("refused", "error", "unavailable"):
            with self.subTest(status=status):
                envelope = {**_VALID_ENVELOPE, "status": status}

                self.assertEqual(
                    self._error_code_for(json.dumps(envelope)), "agent_stopped"
                )

    def test_prose_becomes_agent_stopped_envelope(self) -> None:
        response = "The agent stopped.\nNo structured reply was produced."

        result = clerk_envelope_guard._on_transform_llm_output(response)

        self.assertEqual(
            result,
            json.dumps(
                {
                    "status": "error",
                    "outcome": "agent stopped before giving a valid reply",
                    "ids": [],
                    "items": [],
                    "readback": None,
                    "error": {
                        "code": "agent_stopped",
                        "message": "The agent stopped. No structured reply was produced.",
                    },
                },
                separators=(",", ":"),
            ),
        )

    def test_broken_json_reply_says_where_it_breaks(self) -> None:
        valid = json.dumps(_VALID_ENVELOPE)
        for response, reason in (
            (valid[:-1], f"Expecting ',' delimiter at character {len(valid) - 1} of {len(valid) - 1}"),
            (valid.replace("read completed", "read\ncompleted"), "Invalid control character"),
            (valid[:-1] + ', "x": NaN}', "[Invalid JSON constant]"),
            (valid.replace('"ids"', '"id"'), "its keys or types are not those of the envelope"),
        ):
            with self.subTest(reason=reason):
                reply = json.loads(clerk_envelope_guard._on_transform_llm_output(response))
                self.assertIn(reason, reply["error"]["message"])

    def test_the_place_of_a_break_quotes_no_text_of_the_reply(self) -> None:
        envelope = {**_VALID_ENVELOPE, "outcome": "x" * 300 + "withheld<break>"}
        response = json.dumps(envelope).replace("<break>", "\n")
        reply = json.loads(clerk_envelope_guard._on_transform_llm_output(response))
        self.assertNotIn("withheld", reply["error"]["message"])

    def test_json_missing_a_required_key_becomes_agent_stopped(self) -> None:
        envelope = dict(_VALID_ENVELOPE)
        del envelope["readback"]

        self.assertEqual(
            self._error_code_for(json.dumps(envelope)), "agent_stopped"
        )

    def test_prose_followed_by_json_missing_a_required_key_becomes_agent_stopped(
        self,
    ) -> None:
        envelope = dict(_VALID_ENVELOPE)
        del envelope["readback"]

        self.assertEqual(
            self._error_code_for(f"some prose\n{json.dumps(envelope)}"),
            "agent_stopped",
        )

    def test_json_with_extra_top_level_key_becomes_agent_stopped(self) -> None:
        envelope = {**_VALID_ENVELOPE, "extra": True}

        self.assertEqual(
            self._error_code_for(json.dumps(envelope)), "agent_stopped"
        )

    def test_status_outside_allowed_set_becomes_agent_stopped(self) -> None:
        envelope = {**_VALID_ENVELOPE, "status": "complete"}

        self.assertEqual(
            self._error_code_for(json.dumps(envelope)), "agent_stopped"
        )

    def test_error_message_is_truncated_after_collapsing_newlines(self) -> None:
        response = "a" * 190 + "\r\n" + "b" * 20

        result = json.loads(clerk_envelope_guard._on_transform_llm_output(response))

        self.assertEqual(result["error"]["message"], "a" * 190 + " " + "b" * 9)
        self.assertEqual(len(result["error"]["message"]), 200)

    def test_registers_hooks_and_holds_the_stream(self) -> None:
        hooks: dict[str, Any] = {}

        class HookContext:
            def register_hook(self, name: str, callback: Any, *, hold_stream: bool = False) -> None:
                hooks[name] = hold_stream

        clerk_envelope_guard.register(HookContext())

        self.assertEqual(
            hooks, {"pre_llm_call": False, "post_tool_call": False, "transform_llm_output": True}
        )

    def _error_code_for(self, response: str) -> str:
        result = json.loads(clerk_envelope_guard._on_transform_llm_output(response))
        return result["error"]["code"]


class ToolEvidenceTests(unittest.TestCase):
    """An ok reply stands only on what the tools of the same turn did."""

    turn = {"session_id": "s1", "turn_id": "t1"}

    def setUp(self) -> None:
        clerk_envelope_guard._turns.clear()

    def _run(self, request: str, calls: list[tuple], first: bool = True, **envelope: Any) -> dict[str, Any]:
        """Play one turn and return the reply the caller gets."""
        clerk_envelope_guard._on_pre_llm_call(user_message=request, is_first_turn=first, **self.turn)
        for name, args, result, *status in calls:
            clerk_envelope_guard._on_post_tool_call(
                tool_name=name, args=args, result=result, status=status[0] if status else "ok", **self.turn
            )
        reply = json.dumps({**_VALID_ENVELOPE, **envelope})
        return json.loads(clerk_envelope_guard._on_transform_llm_output(reply, **self.turn) or reply)

    def test_claimed_create_after_reads_only_is_withheld(self) -> None:
        reply = self._run(
            "Find the open photo import task, or create one.",
            [("mcp__tracker__tasks_list", {"q": "photo"}, '{"result": "[]"}')] * 4,
            outcome="No open task was found; created a task.", ids=["123"], readback={"id": 123, "title": "Import"},
        )

        self.assertEqual((reply["status"], reply["error"]["code"]), ("error", "unbacked_reply"))
        self.assertIn("Nothing was changed", reply["error"]["message"])
        self.assertEqual((reply["ids"], reply["readback"]), ([], None))

    def test_write_that_succeeded_passes_unchanged(self) -> None:
        for name, args in (
            ("mcp__tracker__tasks_create", {"title": "Import photos"}),
            ("mcp__tracker__task_comm_2033ae8c", {"task": 11854}),
            ("mcp__tracker__do_action", {"action": "tasks_relations_create"}),
            ("mcp__desk__add_ticket_tag", {"ticket_id": 11854}),
        ):
            with self.subTest(tool=name):
                clerk_envelope_guard._turns.clear()
                reply = self._run(
                    "Do it.", [(name, args, _TASK_LIST)],
                    outcome="Created the task.", ids=["11854"], readback={"id": 11854},
                )
                self.assertEqual((reply["status"], reply["readback"]), ("ok", {"id": 11854}))

    def test_failed_write_or_local_tool_does_not_back_a_reply(self) -> None:
        for name, result, status in (
            ("mcp__tracker__tasks_update", '{"error": "timeout"}', "error"),
            ("mcp__tracker__tasks_update", '{"result": "{\\"ok\\": false}"}', "ok"),
            ("todo_list", "{}", "ok"),
        ):
            with self.subTest(tool=name, result=result):
                clerk_envelope_guard._turns.clear()
                reply = self._run(
                    "Update 11854.", [(name, {"id": 11854}, result, status)],
                    outcome="Updated the task.", ids=["11854"], readback={"id": 11854},
                )
                self.assertEqual(reply["error"]["code"], "unbacked_reply")

    def test_write_of_an_earlier_turn_does_not_back_a_reply(self) -> None:
        clerk_envelope_guard._on_post_tool_call(
            tool_name="mcp__tracker__tasks_create", args={}, result=_TASK_LIST, status="ok",
            session_id="s1", turn_id="t0",
        )
        reply = self._run(
            "Add a comment to 11854.", [], first=False,
            outcome="Comment added.", ids=["11854"], readback={"task": 11854},
        )

        self.assertEqual(reply["error"]["code"], "unbacked_reply")

    def test_id_that_no_tool_returned_is_withheld(self) -> None:
        for envelope in ({"ids": ["1185"]}, {"ids": ["11854"], "readback": {"comment_id": 16035}}):
            with self.subTest(envelope=envelope):
                clerk_envelope_guard._turns.clear()
                reply = self._run(
                    "Label it.", [("mcp__tracker__tasks_update", {}, _TASK_LIST)], outcome="Done.", **envelope
                )
                self.assertEqual(reply["error"]["code"], "unbacked_reply")
                self.assertIn("read the record before you try again", reply["error"]["message"])

    def test_first_turn_without_a_tool_answer_is_withheld(self) -> None:
        for envelope in ({"outcome": "No matching tasks."}, {"outcome": "Label exists.", "ids": ["27"]}):
            with self.subTest(envelope=envelope):
                clerk_envelope_guard._turns.clear()
                reply = self._run("List open tasks, label 27.", [], **envelope)
                self.assertEqual(reply["error"]["code"], "unbacked_reply")

    def test_advice_needs_no_tool(self) -> None:
        reply = self._run("How do I structure 30 items?", [], outcome="Use one epic with 30 children.")

        self.assertEqual((reply["status"], reply["outcome"]), ("ok", "Use one epic with 30 children."))

    def test_follow_up_may_answer_from_the_conversation(self) -> None:
        clerk_envelope_guard._on_pre_llm_call(
            conversation_history=[{"role": "tool", "content": _TASK_LIST}], is_first_turn=False, **self.turn
        )
        reply = self._run("Which id was that?", [], first=False, outcome="It is 11854.", ids=["11854"])

        self.assertEqual(reply["status"], "ok")

    def test_read_that_fills_readback_keeps_its_answer(self) -> None:
        reply = self._run(
            "Read 11854.", [("mcp__tracker__tasks_read", {"id": 11854}, _TASK_LIST)],
            outcome="Read the task.", ids=["11854"], readback={"id": 11854},
        )

        self.assertEqual(
            (reply["status"], reply["ids"], reply["readback"], reply["outcome"]),
            ("ok", ["11854"], None, "Read the task."),
        )

    def test_write_word_without_a_write_is_marked(self) -> None:
        reply = self._run(
            "Label and comment 11854.", [("mcp__tracker__tasks_read", {"id": 11854}, _TASK_LIST)],
            outcome="Label already present; comment added.", ids=["11854"],
        )

        self.assertEqual(reply["status"], "ok")
        self.assertTrue(reply["outcome"].endswith("(Checked: no write succeeded in this run.)"))

    def test_finished_write_claim_without_a_write_is_withheld(self) -> None:
        for outcome in (
            "No open task matching this subject was found, so one task was created in the inbox.",
            "Added comment to task 11854 with the findings.",
            "Created a task for the follow-up work.",
        ):
            with self.subTest(outcome=outcome):
                clerk_envelope_guard._turns.clear()
                reply = self._run(
                    "File it.", [("mcp__tracker__tasks_list", {}, _TASK_LIST)], outcome=outcome, ids=["11854"]
                )
                self.assertEqual((reply["error"]["code"], reply["ids"]), ("unbacked_reply", []))

    def test_read_that_describes_earlier_writes_keeps_its_answer(self) -> None:
        for outcome in (
            "Read the task; it was created on 2026-12-19 by the clerk, created 2026-12-19.",
            "Found two tasks updated since 2026-12-17.",
            "These tickets were created within the past 24 hours.",
            "These tickets were updated in the last 24 hours.",
            "That title already exists as 11854, so no new task was created.",
            "Read the task and returned its state and created time. Nothing was changed.",
        ):
            with self.subTest(outcome=outcome):
                clerk_envelope_guard._turns.clear()
                reply = self._run(
                    "Read it.", [("mcp__tracker__tasks_read", {}, _TASK_LIST)], outcome=outcome, ids=["11854"]
                )
                self.assertEqual((reply["status"], reply["ids"]), ("ok", ["11854"]))

    def test_text_quoted_from_a_tool_result_is_no_claim(self) -> None:
        article = 'Rotation is done; no task link yet.\nMoved new->open. The "blue" label was removed.'
        result = json.dumps({"result": json.dumps({"id": 11854, "body": article})})
        for readback in (None, {"id": 11854}):
            with self.subTest(readback=readback):
                clerk_envelope_guard._turns.clear()
                reply = self._run(
                    "Return the last article of 11854.", [("mcp__desk__get_ticket", {"id": 11854}, result)],
                    outcome=f"Read ticket 11854. Article: {article}", ids=["11854"], readback=readback,
                )
                self.assertEqual((reply["status"], reply["readback"]), ("ok", None))
                self.assertTrue(reply["outcome"].endswith("(Checked: no write succeeded in this run.)"))

    def test_single_clause_that_echoes_a_tool_result_stays_a_claim(self) -> None:
        result = json.dumps({"id": 11854, "history": "Checked the disk. Added a comment. Closed the window."})
        for outcome in ("Added a comment.", "Read task 11854. Added a comment."):
            with self.subTest(outcome=outcome):
                clerk_envelope_guard._turns.clear()
                reply = self._run(
                    "Comment on 11854.", [("mcp__tracker__tasks_read", {"id": 11854}, result)],
                    outcome=outcome, ids=["11854"], readback={"id": 11854},
                )
                self.assertEqual(reply["error"]["code"], "unbacked_reply")

    def test_text_quoted_from_the_request_stays_a_claim(self) -> None:
        reply = self._run(
            "Add this comment to 11854: Moved the disk.", [("mcp__tracker__tasks_read", {"id": 11854}, _TASK_LIST)],
            outcome="Added the comment. Moved the disk.", ids=["11854"],
        )

        self.assertEqual(reply["error"]["code"], "unbacked_reply")

    def test_failure_reply_needs_no_evidence(self) -> None:
        error = {"code": "not_found", "message": "Missing"}

        self.assertEqual(self._run("Read 1.", [], status="error", ids=["1"], error=error)["error"], error)

    def test_kept_turns_are_bounded(self) -> None:
        for number in range(clerk_envelope_guard._MAX_TURNS + 5):
            clerk_envelope_guard._on_pre_llm_call(session_id="s", turn_id=str(number))

        self.assertEqual(len(clerk_envelope_guard._turns), clerk_envelope_guard._MAX_TURNS)


if __name__ == "__main__":
    unittest.main()
