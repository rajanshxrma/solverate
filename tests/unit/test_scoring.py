from solverate.harness import AttemptRecord, TaskRun
from solverate.sandbox import SandboxResult
from solverate.scoring import build_report


def _passing_attempt(n: int) -> AttemptRecord:
    return AttemptRecord(
        attempt_number=n,
        raw_output="```python\ndef f(): return 1\n```",
        patch_error=None,
        sandbox_result=SandboxResult(passed=True, exit_code=0, stdout="1 passed", duration_sec=0.1),
        latency_sec=0.5,
    )


def _failing_attempt(n: int, timed_out: bool = False) -> AttemptRecord:
    return AttemptRecord(
        attempt_number=n,
        raw_output="```python\ndef f(): return 2\n```",
        patch_error=None,
        sandbox_result=SandboxResult(
            passed=False, exit_code=1, stdout="1 failed", duration_sec=0.1, timed_out=timed_out
        ),
        latency_sec=0.5,
    )


def _unparsable_attempt(n: int) -> AttemptRecord:
    return AttemptRecord(
        attempt_number=n,
        raw_output="not valid python at all (((",
        patch_error="extracted code is not valid Python",
        sandbox_result=None,
        latency_sec=0.5,
    )


def test_build_report_basic_rates():
    runs = [
        TaskRun("solved_first_try", "strings", "fix", True, 1, [_passing_attempt(1)]),
        TaskRun(
            "solved_on_retry",
            "lists",
            "implement",
            True,
            2,
            [_failing_attempt(1), _passing_attempt(2)],
        ),
        TaskRun(
            "never_solved",
            "strings",
            "implement",
            False,
            None,
            [_failing_attempt(1), _failing_attempt(2)],
        ),
        TaskRun(
            "unparsable",
            "math",
            "implement",
            False,
            None,
            [_unparsable_attempt(1), _unparsable_attempt(2)],
        ),
    ]
    report = build_report(runs, agent_name="test-agent", max_attempts=2)

    assert report["n_tasks"] == 4
    assert report["summary"]["solved_attempt1"] == 1
    assert report["summary"]["solved_with_retry_total"] == 2
    assert report["summary"]["rescued_by_retry"] == 1
    assert report["summary"]["solve_rate_attempt1_only"] == 0.25
    assert report["summary"]["solve_rate_with_retry"] == 0.5

    assert report["ablation_retry_effect"]["tasks_rescued"] == ["solved_on_retry"]

    by_category = report["by_category"]
    assert by_category["strings"]["total"] == 2
    assert by_category["strings"]["solved"] == 1

    failure_modes = report["failure_modes"]
    assert failure_modes["tests_failed"] == 1  # never_solved
    assert failure_modes["unparsable_patch"] == 1  # unparsable


def test_build_report_empty_suite_does_not_divide_by_zero():
    report = build_report([], agent_name="test-agent", max_attempts=2)
    assert report["n_tasks"] == 0
    assert report["summary"]["solve_rate_attempt1_only"] == 0.0
    assert report["summary"]["solve_rate_with_retry"] == 0.0


def test_build_report_sandbox_timeout_classified_separately():
    runs = [
        TaskRun("timed_out", "sorting", "fix", False, None, [_failing_attempt(1, timed_out=True)]),
    ]
    report = build_report(runs, agent_name="test-agent", max_attempts=1)
    assert report["failure_modes"]["sandbox_timeout"] == 1
