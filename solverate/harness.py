"""The actual eval loop: task -> agent attempt -> patch application -> sandbox
-> score, with an optional one-shot self-correction retry.

This module is deliberately agent-agnostic and sandbox-agnostic in the sense
that it only calls the interfaces in agents/base.py and sandbox.py; it
never assumes MLX, and it never assumes the sandbox is Docker specifically
(a future in-process or gVisor sandbox could implement the same
`run_tests(files, timeout_sec) -> SandboxResult` shape).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from solverate.agents.base import Agent
from solverate.patch import PatchError, extract_full_file
from solverate.sandbox import DockerSandbox, SandboxResult
from solverate.task import Task


@dataclass
class AttemptRecord:
    attempt_number: int  # 1 = first try, 2 = retry
    raw_output: str
    patch_error: str | None
    sandbox_result: SandboxResult | None
    latency_sec: float


@dataclass
class TaskRun:
    task_id: str
    category: str
    kind: str
    solved: bool
    solved_on_attempt: int | None  # 1, 2, or None if never solved
    attempts: list[AttemptRecord] = field(default_factory=list)


def run_task(task: Task, agent: Agent, sandbox: DockerSandbox, max_attempts: int = 2) -> TaskRun:
    """Run one task through: agent -> patch -> sandbox, with up to
    `max_attempts` tries. Attempt 2+ feeds the real pytest failure output
    from the previous attempt back to the agent (self-correction)."""
    attempts: list[AttemptRecord] = []
    feedback: str | None = None
    solved_on: int | None = None

    for attempt_num in range(1, max_attempts + 1):
        response = agent.generate_patch(task, feedback=feedback)

        patch_error: str | None = None
        sandbox_result: SandboxResult | None = None

        try:
            extracted = extract_full_file(response.raw_output)
        except PatchError as exc:
            patch_error = str(exc)
        else:
            files = {
                task.entry_file: extracted.new_source,
                "tests/test_solution.py": task.test_code(),
            }
            sandbox_result = sandbox.run_tests(files, timeout_sec=task.timeout_sec)

        attempts.append(
            AttemptRecord(
                attempt_number=attempt_num,
                raw_output=response.raw_output,
                patch_error=patch_error,
                sandbox_result=sandbox_result,
                latency_sec=response.latency_sec,
            )
        )

        if sandbox_result is not None and sandbox_result.passed:
            solved_on = attempt_num
            break

        # Build feedback for the next attempt, if any.
        if patch_error is not None:
            feedback = f"Your last response could not be applied as a patch: {patch_error}"
        elif sandbox_result is not None:
            feedback = sandbox_result.stdout

    return TaskRun(
        task_id=task.id,
        category=task.category,
        kind=task.kind,
        solved=solved_on is not None,
        solved_on_attempt=solved_on,
        attempts=attempts,
    )


def run_suite(tasks: list[Task], agent: Agent, sandbox: DockerSandbox, max_attempts: int = 2) -> list[TaskRun]:
    return [run_task(task, agent, sandbox, max_attempts=max_attempts) for task in tasks]
