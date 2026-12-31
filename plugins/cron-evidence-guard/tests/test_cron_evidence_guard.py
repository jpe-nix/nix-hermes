"""Exercise the registered cron hooks without loading Hermes."""

import importlib.util
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1] / "__init__.py"
SPEC = importlib.util.spec_from_file_location("cron_evidence_guard", PLUGIN)
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)

JOBS = {
    "archive": {"evidence": "save"},
    "summary": {"evidence": "report"},
    "notes": {"evidence": "save", "sources": ["read_file"]},
    "digest": {"evidence": "report", "sources": ["list_*", "search"], "silent": False},
}
READ = ("read_file", '{"content":"x","error":null}')
WRITE = ("write_file", '{"bytes_written":0}')
LIST = ("list_items", "no matches")
BATCH = ("memory", {"success": True, "unchanged_operations": [1]}, "ok")
SILENT = "[SILENT]"
FAIL = "[CRON_FAILURE]\n"
NO_SAVE = FAIL + "The run had something to save, but nothing was saved."
NO_READ = FAIL + "No source call succeeded in this run."
CASES = {
    "save then read": ("archive", [WRITE, READ], "Saved", None),
    "edit": ("archive", [("patch", {"success": True})], "Edited", None),
    "duplicate edit": ("archive", [("patch", {"success": True, "no_change": True})], "Edited", NO_SAVE),
    "duplicate": ("archive", [("memory", {"success": True, "unchanged": True})], "Saved", NO_SAVE),
    "pending": ("archive", [("memory", {"success": True, "staged": True})], "Saved", NO_SAVE),
    "all duplicates": ("archive", [(*BATCH, {"operations": [{}]})], "Saved", NO_SAVE),
    "mixed batch": ("archive", [(*BATCH, {"operations": [{}, {}]})], "Saved", None),
    "failed write": ("archive", [("write_file", {"bytes_written": 0, "error": "full"})], "Saved", NO_SAVE),
    "crash": ("archive", [(*WRITE, "error")], "Saved", NO_SAVE),
    "read only": ("archive", [READ], "Saved", NO_SAVE),
    "silent read": ("archive", [READ], SILENT, None),
    "silent after refused save": ("archive", [READ, ("memory", {"success": False})], SILENT, NO_SAVE),
    "silent after staged save": ("archive", [READ, ("memory", {"success": True, "staged": True})], SILENT, NO_SAVE),
    "silent after crash": ("archive", [READ, (*WRITE, "error")], SILENT, NO_SAVE),
    "silent after retry": ("archive", [READ, (*WRITE, "error"), WRITE], SILENT, None),
    "report ignores refused save": ("summary", [READ, (*WRITE, "error")], SILENT, None),
    "silent without read": ("archive", [], SILENT, NO_READ),
    "save outside sources": ("notes", [WRITE], "Saved", None),
    "wrong source": ("notes", [WRITE], SILENT, NO_READ),
    "right source": ("notes", [READ, WRITE], SILENT, None),
    "report": ("summary", [READ], "Summary", None),
    "unsupported report": ("summary", [], "Summary", NO_READ),
    "silent report": ("summary", [], SILENT, NO_READ),
    "discovery": ("summary", [(t, {}) for t in ("skill_view", "skills_list", "tool_search", "tool_describe")],
                  "Summary", NO_READ),
    "refused": ("summary", [("memory", {"success": False})], SILENT, NO_READ),
    "failed result": ("summary", [("search", '{"ok":false}')], "Summary", NO_READ),
    "pattern": ("digest", [LIST], "Digest", None),
    "literal": ("digest", [("search", [])], "Digest", None),
    "unrelated": ("digest", [READ], "Digest", NO_READ),
    "required reply": ("digest", [LIST], SILENT, FAIL + "This job requires a report."),
    "own failure": ("archive", [], FAIL + "reason", None),
    "inline failure": ("archive", [WRITE], "[CRON_FAILURE] reason", FAIL + "reason"),
    "leading space": ("archive", [WRITE], " " + FAIL + "reason", FAIL + "reason"),
    "unlisted": ("other", [], "[CRON_FAILURE] reason", None),
    "chat": (None, [WRITE], "[CRON_FAILURE] reason", None),
}


class Context:
    def __init__(self, jobs=JOBS):
        self.get_config = {"jobs": jobs}.get
        self.hooks = {}
        self.register_hook = self.hooks.__setitem__
        self.run = None
        guard.register(self)

    def tool(self, name, result, status="ok", args=None):
        self.hooks["post_tool_call"](tool_name=name, result=result, status=status, args=args, turn_id="tool")

    def current_cron_execution(self):
        return self.run


@patch.dict("sys.modules", {"cron.scheduler_turn_verdict": SimpleNamespace(CRON_FAILURE_MARKER="[CRON_FAILURE]")})
class CronEvidenceTest(unittest.TestCase):
    def test_replies(self):
        ctx = Context()
        for name, (job, calls, reply, expected) in CASES.items():
            with self.subTest(name):
                ctx.run = SimpleNamespace(job_name=job, execution_id=name) if job else None
                for call in calls:
                    ctx.tool(*call)
                self.assertEqual(ctx.hooks["transform_llm_output"](response_text=reply, turn_id="final"), expected)

    def test_overlapping_runs_and_eviction(self):
        ctx = Context()
        ctx.run = SimpleNamespace(job_name="archive", execution_id="first")
        ctx.tool(*WRITE)
        ctx.run.execution_id = "second"
        finish = ctx.hooks["transform_llm_output"]
        self.assertEqual(finish("Saved"), NO_SAVE)
        ctx.run.execution_id = "first"
        self.assertIsNone(finish("Saved"))
        self.assertEqual(finish("Saved"), NO_SAVE)
        for i in range(guard.MAX_RUNS + 1):
            ctx.run.execution_id = str(i)
            ctx.tool(*WRITE)
        ctx.run.execution_id = "0"
        self.assertEqual(finish("Saved"), NO_SAVE)
        ctx.run.execution_id = "1"
        self.assertIsNone(finish("Saved"))

    def test_invalid_entries_log_once_and_leave_other_jobs_active(self):
        invalid = {"bad": {"evidence": []}, "typo": {"evidence": "save", "silent": "false"},
                   "wrong": {"evidence": "report", "sources": [None]}, "missing": None}
        with self.assertLogs(guard.logger, "WARNING") as logs:
            ctx = Context({**invalid, **JOBS})
            for name in (*invalid, "bad"):
                ctx.run = SimpleNamespace(job_name=name, execution_id=name)
                self.assertIsNone(ctx.hooks["transform_llm_output"]("Hello"))
            ctx.run = SimpleNamespace(job_name="archive", execution_id="valid")
            self.assertEqual(ctx.hooks["transform_llm_output"]("Saved"), NO_SAVE)
        self.assertEqual(len(logs.records), len(invalid))

    def test_off_by_default(self):
        self.assertFalse(Context({}).hooks)
        with self.assertLogs(guard.logger) as logs:
            self.assertFalse(Context([]).hooks)
        self.assertEqual(len(logs.records), 1)

    def test_missing_support(self):
        for missing in (patch.object(Context, "current_cron_execution", None),
                        patch.dict("sys.modules", {"cron.scheduler_turn_verdict": SimpleNamespace()})):
            with missing, self.assertLogs(guard.logger) as logs:
                self.assertFalse(Context().hooks)
            self.assertEqual(len(logs.records), 1)
