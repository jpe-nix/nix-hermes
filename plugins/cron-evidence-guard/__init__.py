"""Check each scheduled reply against successful tool calls in its own execution."""

import json
import logging
from fnmatch import fnmatchcase
from threading import Lock
from typing import Any

logger = logging.getLogger(__name__)
FAILURE = "[CRON_FAILURE]"
DISCOVERY = {"skill_view", "skills_list", "tool_search", "tool_describe"}
SAVES = {"write_file", "patch", "memory"}
MAX_RUNS = 256


def _supported(ctx: Any) -> bool:
    if not callable(getattr(ctx, "current_cron_execution", None)):
        return False
    try:
        from cron.scheduler_turn_verdict import CRON_FAILURE_MARKER
    except ImportError:
        return False
    return CRON_FAILURE_MARKER == FAILURE


def _valid(name: str, job: Any) -> bool:
    if not isinstance(name, str) or not name.strip() or not isinstance(job, dict):
        return False
    sources = job.get("sources", [])
    return (
        job.keys() <= {"evidence", "sources", "silent"}
        and job.get("evidence") in ("save", "report")
        and isinstance(job.get("silent", True), bool)
        and isinstance(sources, list)
        and all(isinstance(pattern, str) and pattern.strip() for pattern in sources)
    )


def _saved(tool: str, data: dict, args: Any) -> bool:
    if tool not in SAVES or any(data.get(k) for k in ("no_change", "unchanged")):
        return False
    # Memory marks duplicates by operation number in a batch. A mixed batch still saves work.
    operations = args.get("operations") if isinstance(args, dict) else None
    if tool == "memory" and operations and len(data.get("unchanged_operations", [])) == len(operations):
        return False
    return data.get("success") is True or "bytes_written" in data


def register(ctx: Any) -> None:
    if not _supported(ctx):
        logger.warning("Cron evidence guard needs current_cron_execution and [CRON_FAILURE]. Guard inactive.")
        return
    configured = ctx.get_config("jobs", {})
    if not isinstance(configured, dict):
        logger.warning("Ignoring invalid cron evidence jobs. Expected a mapping.")
        return
    jobs = {name: job for name, job in configured.items() if _valid(name, job)}
    for name in configured.keys() - jobs.keys():
        logger.warning("Ignoring invalid cron evidence policy for %r.", name)
    if not jobs:
        return

    runs: dict[str, set[str]] = {}
    lock = Lock()

    def post_tool_call(tool_name: str, result: Any, status: str, args: Any = None, **_: Any) -> None:
        run = ctx.current_cron_execution()
        if run is None or run.job_name not in jobs:
            return
        try:
            data = json.loads(result) if isinstance(result, str) else result
        except (ValueError, RecursionError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        failed = status != "ok" or data.get("error") or data.get("staged") or False in (data.get("success"), data.get("ok"))
        sources = jobs[run.job_name].get("sources")
        source = any(fnmatchcase(tool_name, p) for p in sources) if sources else tool_name not in DISCOVERY
        hits = {"refused": tool_name in SAVES} if failed else {"read": source, "saved": _saved(tool_name, data, args)}
        found = {kind for kind, hit in hits.items() if hit}
        if found:
            with lock:
                runs[run.execution_id] = runs.pop(run.execution_id, set()) | found
                if len(runs) > MAX_RUNS:
                    runs.pop(next(iter(runs)))

    def transform_llm_output(response_text: str, **_: Any) -> str | None:
        run = ctx.current_cron_execution()
        if run is None or run.job_name not in jobs:
            return None
        with lock:
            found = runs.pop(run.execution_id, set())
        job = jobs[run.job_name]
        reply = response_text.strip()
        if reply.startswith(FAILURE):
            if response_text.splitlines()[0].rstrip() == FAILURE:
                return None
            return f"{FAILURE}\n{reply.removeprefix(FAILURE).strip()}"
        silent = reply == "[SILENT]"
        if silent and not job.get("silent", True):
            return f"{FAILURE}\nThis job requires a report."
        if silent or job["evidence"] == "report":
            if "read" not in found:
                return f"{FAILURE}\nNo source call succeeded in this run."
        if job["evidence"] == "save" and "saved" not in found and (not silent or "refused" in found):
            return f"{FAILURE}\nThe run had something to save, but nothing was saved."
        return None

    ctx.register_hook("post_tool_call", post_tool_call)
    ctx.register_hook("transform_llm_output", transform_llm_output)
