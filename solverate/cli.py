"""Command-line entry point: run the full task suite through a real agent and
a real Docker sandbox, and write results/report.json.

    python -m solverate.cli --tasks tasks --out results/report.json
    python -m solverate.cli --tasks tasks --out results/report.json --max-attempts 1
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from solverate.harness import run_suite
from solverate.sandbox import DockerSandbox, SandboxUnavailableError
from solverate.scoring import build_report
from solverate.task import load_tasks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks", type=Path, default=Path("tasks"))
    parser.add_argument("--out", type=Path, default=Path("results/report.json"))
    parser.add_argument(
        "--model",
        default="mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit",
        help="mlx-lm model repo id to use as the agent under test",
    )
    parser.add_argument("--max-attempts", type=int, default=2)
    args = parser.parse_args(argv)

    tasks = load_tasks(args.tasks)
    print(f"loaded {len(tasks)} tasks from {args.tasks}", file=sys.stderr)

    from solverate.agents.mlx_agent import MLXAgent

    agent = MLXAgent(model_name=args.model)

    try:
        sandbox = DockerSandbox()
    except SandboxUnavailableError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"running suite with agent={agent.name} max_attempts={args.max_attempts}", file=sys.stderr)
    runs = run_suite(tasks, agent, sandbox, max_attempts=args.max_attempts)

    for r in runs:
        status = f"solved (attempt {r.solved_on_attempt})" if r.solved else "FAILED"
        print(f"  {r.task_id:30s} {status}", file=sys.stderr)

    report = build_report(runs, agent_name=agent.name, max_attempts=args.max_attempts)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2))
    print(f"wrote {args.out}", file=sys.stderr)
    print(json.dumps(report["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
