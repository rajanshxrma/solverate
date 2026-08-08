"""End-to-end system test: a real task from tasks/, run through the complete
harness (agent -> patch extraction -> real Docker sandbox -> scoring),
using ScriptedAgent (see tests/fixtures/scripted_agent.py) so this doesn't
require MLX or model weights; but the sandbox, patch application, and
scoring are all real, exercised exactly as they are in the real MLX eval run
that produces results/report.json.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import docker
import pytest

from solverate.harness import run_suite, run_task
from solverate.sandbox import DockerSandbox, IMAGE_NAME, SandboxUnavailableError
from solverate.scoring import build_report
from solverate.task import load_task, load_tasks

sys_path_root = Path(__file__).resolve().parent.parent
import sys

if str(sys_path_root) not in sys.path:
    sys.path.insert(0, str(sys_path_root))

from fixtures.scripted_agent import ScriptedAgent  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
TASKS_DIR = REPO_ROOT / "tasks"


@pytest.fixture(scope="module")
def sandbox_image():
    client = docker.from_env()
    try:
        client.images.get(IMAGE_NAME)
    except docker.errors.ImageNotFound:
        subprocess.run(
            ["docker", "build", "-t", IMAGE_NAME, "-f", "sandbox/Dockerfile", "."],
            check=True,
            cwd=REPO_ROOT,
        )
    return IMAGE_NAME


@pytest.fixture()
def sandbox(sandbox_image):
    try:
        return DockerSandbox(image=sandbox_image)
    except SandboxUnavailableError as exc:
        pytest.skip(f"docker daemon unavailable: {exc}")


CORRECT_BINARY_SEARCH = """
```python
def binary_search(arr, target):
    lo, hi = 0, len(arr) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if arr[mid] == target:
            return mid
        if arr[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
```
"""

WRONG_THEN_CORRECT_TWO_SUM = [
    # attempt 1: plausible-looking but wrong (off-by-one on the range)
    """```python
def two_sum(nums, target):
    for i in range(len(nums) - 1):
        for j in range(i, len(nums)):
            if nums[i] + nums[j] == target:
                return (i, j)
    return None
```""",
    # attempt 2 (after seeing the real pytest failure output): correct
    """```python
def two_sum(nums, target):
    seen = {}
    for i, n in enumerate(nums):
        complement = target - n
        if complement in seen:
            return (seen[complement], i)
        seen[n] = i
    return None
```""",
]

UNPARSABLE_OUTPUT = ["I think the answer involves a loop somewhere, not sure."]


def test_single_task_solved_on_first_attempt(sandbox):
    task = load_task(TASKS_DIR / "binary_search")
    agent = ScriptedAgent({"binary_search": [CORRECT_BINARY_SEARCH]})

    run = run_task(task, agent, sandbox, max_attempts=2)

    assert run.solved is True
    assert run.solved_on_attempt == 1
    assert len(run.attempts) == 1
    assert run.attempts[0].sandbox_result.passed is True


def test_retry_loop_uses_real_failure_feedback_to_recover(sandbox):
    task = load_task(TASKS_DIR / "two_sum")
    agent = ScriptedAgent({"two_sum": WRONG_THEN_CORRECT_TWO_SUM})

    run = run_task(task, agent, sandbox, max_attempts=2)

    assert run.solved is True
    assert run.solved_on_attempt == 2
    assert len(run.attempts) == 2
    assert run.attempts[0].sandbox_result.passed is False
    # the real pytest failure output from attempt 1 must have been captured
    assert "assert" in run.attempts[0].sandbox_result.stdout.lower() or run.attempts[0].sandbox_result.stdout


def test_task_that_never_solves_reports_honest_failure(sandbox):
    task = load_task(TASKS_DIR / "two_sum")
    agent = ScriptedAgent({"two_sum": UNPARSABLE_OUTPUT})

    run = run_task(task, agent, sandbox, max_attempts=2)

    assert run.solved is False
    assert run.solved_on_attempt is None
    assert all(a.patch_error is not None for a in run.attempts)


def test_full_suite_end_to_end_produces_a_valid_report(sandbox):
    """Runs every real shipped task through the real sandbox with a scripted
    agent that solves exactly the tasks we tell it to, and checks the
    resulting report.json shape is internally consistent. This validates the
    harness plumbing, not model capability; see README > Results for the
    real MLX numbers."""
    tasks = load_tasks(TASKS_DIR)

    # Solve every task correctly on the first attempt except one, which we
    # deliberately leave unsolved, so the report has a genuine mix to check.
    script = {}
    for t in tasks:
        if t.id == "gcd_lcm":
            script[t.id] = ["```python\ndef gcd_lcm(a, b):\n    return (1, 1)\n```"]  # wrong on purpose
        else:
            script[t.id] = [_reference_solution_block(t.id)]

    agent = ScriptedAgent(script)
    runs = run_suite(tasks, agent, sandbox, max_attempts=1)
    report = build_report(runs, agent_name=agent.name, max_attempts=1)

    assert report["n_tasks"] == len(tasks)
    solved_ids = {r["task_id"] for r in report["tasks"] if r["solved"]}
    assert "gcd_lcm" not in solved_ids
    assert len(solved_ids) == len(tasks) - 1
    assert report["summary"]["solve_rate_attempt1_only"] == pytest.approx((len(tasks) - 1) / len(tasks))


def _reference_solution_block(task_id: str) -> str:
    # Imported lazily to avoid coupling this test file's import order to the
    # scripts/ directory being on sys.path at module load time.
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "validate_tasks", REPO_ROOT / "scripts" / "validate_tasks.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    src = module.REFERENCE_SOLUTIONS[task_id]
    return f"```python\n{src}\n```"
