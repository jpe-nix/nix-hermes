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
    "ids": ["ABC-1"],
    "items": [],
    "readback": {"id": "ABC-1"},
    "error": None,
}


class ClerkEnvelopeGuardTests(unittest.TestCase):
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

    def test_registers_transform_hook(self) -> None:
        hooks: dict[str, Any] = {}

        class HookContext:
            def register_hook(self, name: str, callback: Any) -> None:
                hooks[name] = callback

        clerk_envelope_guard.register(HookContext())

        self.assertEqual(set(hooks), {"transform_llm_output"})

    def _error_code_for(self, response: str) -> str:
        result = json.loads(clerk_envelope_guard._on_transform_llm_output(response))
        return result["error"]["code"]


if __name__ == "__main__":
    unittest.main()
