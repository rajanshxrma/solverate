"""Aggregate a list of TaskRun into the report.json shape, including the
retry ablation (attempt-1-only solve rate vs. attempt-1-or-2 solve rate) and
a per-category breakdown.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Any

from solverate.harness import TaskRun


def build_report(runs: list[TaskRun], agent_name: str, max_attempts: int) -> dict[str, Any]:
    n = len(runs)
    solved_attempt1 = sum(1 for r in runs if r.solved_on_attempt == 1)
    solved_by_attempt2 = sum(1 for r in runs if r.solved)
    retry_rescued = sum(1 for r in runs if r.solved_on_attempt == 2)

    by_category: dict[str, dict[str, Any]] = defaultdict(lambda: {"total": 0, "solved": 0, "task_ids": []})
    for r in runs:
        bucket = by_category[r.category]
        bucket["total"] += 1
        bucket["solved"] += int(r.solved)
        bucket["task_ids"].append(r.task_id)

    by_kind: dict[str, dict[str, Any]] = defaultdict(lambda: {"total": 0, "solved": 0})
    for r in runs:
        bucket = by_kind[r.kind]
        bucket["total"] += 1
        bucket["solved"] += int(r.solved)

    failure_modes: dict[str, int] = defaultdict(int)
    for r in runs:
        if r.solved:
            continue
        last = r.attempts[-1]
        if last.patch_error:
            failure_modes["unparsable_patch"] += 1
        elif last.sandbox_result and last.sandbox_result.timed_out:
            failure_modes["sandbox_timeout"] += 1
        elif last.sandbox_result is not None:
            failure_modes["tests_failed"] += 1
        else:
            failure_modes["unknown"] += 1

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "agent": agent_name,
        "max_attempts": max_attempts,
        "n_tasks": n,
        "summary": {
            "solve_rate_attempt1_only": round(solved_attempt1 / n, 4) if n else 0.0,
            "solve_rate_with_retry": round(solved_by_attempt2 / n, 4) if n else 0.0,
            "solved_attempt1": solved_attempt1,
            "solved_with_retry_total": solved_by_attempt2,
            "rescued_by_retry": retry_rescued,
        },
        "ablation_retry_effect": {
            "description": (
                "Comparison of solve rate with a single attempt vs. allowing "
                "one self-correction retry that feeds the real sandboxed "
                "pytest failure output back to the agent."
            ),
            "attempt1_solve_rate": round(solved_attempt1 / n, 4) if n else 0.0,
            "attempt1_or_2_solve_rate": round(solved_by_attempt2 / n, 4) if n else 0.0,
            "tasks_rescued_by_retry": retry_rescued,
            "tasks_rescued": [r.task_id for r in runs if r.solved_on_attempt == 2],
        },
        "by_category": dict(by_category),
        "by_kind": dict(by_kind),
        "failure_modes": dict(failure_modes),
        "tasks": [_task_run_to_dict(r) for r in runs],
    }
    return report


def _task_run_to_dict(run: TaskRun) -> dict[str, Any]:
    d = asdict(run)
    return d
