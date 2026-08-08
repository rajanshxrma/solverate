"""A deterministic, canned-response "agent" used ONLY to test the harness's
own plumbing (patch extraction, real Docker sandbox execution, scoring,
retry loop) without requiring MLX, model weights, or any network access.

This is NOT a stand-in for real eval numbers. The real solve-rate numbers in
results/report.json come exclusively from solverate.agents.mlx_agent.MLXAgent
actually generating text with a real local model; see scripts/run_eval.py
and README > Results. ScriptedAgent exists purely so CI (which has no Apple
silicon and doesn't download model weights) can still exercise the complete
task -> agent -> patch -> sandbox -> score pipeline for real, end to end,
against the real Docker sandbox.
"""
from __future__ import annotations

import time
from typing import Callable, Optional

from solverate.agents.base import Agent, AgentResponse
from solverate.task import Task


class ScriptedAgent(Agent):
    """Returns pre-written responses keyed by (task_id, attempt_index).

    `script` maps task_id -> list of raw response strings, one per attempt
    (index 0 = first attempt, index 1 = retry, ...). If a task runs out of
    scripted responses, the last one is repeated.
    """

    def __init__(self, script: dict[str, list[str]]):
        self._script = script
        self._call_count: dict[str, int] = {}

    @property
    def name(self) -> str:
        return "scripted-test-fixture"

    def generate_patch(self, task: Task, feedback: Optional[str] = None) -> AgentResponse:
        idx = self._call_count.get(task.id, 0)
        self._call_count[task.id] = idx + 1

        responses = self._script.get(task.id, [])
        if not responses:
            raise KeyError(f"no scripted response for task {task.id!r}")
        raw = responses[min(idx, len(responses) - 1)]

        return AgentResponse(
            raw_output=raw,
            model_name=self.name,
            latency_sec=0.0,
            metadata={"attempt_index": idx},
        )
