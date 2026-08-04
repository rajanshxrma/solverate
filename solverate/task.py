"""Task loading and representation.

A task lives on disk as a directory under tasks/<task_id>/ with:
  task.json          -- metadata (id, category, kind, prompt, entry_file, timeout)
  solution.py         -- the starter file the agent must fix or complete
  tests/test_solution.py -- the held-out tests used to score the patched file

Tasks are intentionally small and hand-built (see README > Data) so the whole
suite can run end to end, with a real local model, on a 16GB laptop.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


TaskKind = Literal["implement", "fix"]


@dataclass(frozen=True)
class Task:
    id: str
    category: str
    kind: TaskKind
    prompt: str
    entry_file: str
    function_name: str
    timeout_sec: int
    dir: Path

    @property
    def starter_path(self) -> Path:
        return self.dir / self.entry_file

    @property
    def test_path(self) -> Path:
        return self.dir / "tests" / "test_solution.py"

    def starter_code(self) -> str:
        return self.starter_path.read_text()

    def test_code(self) -> str:
        return self.test_path.read_text()


def load_task(task_dir: Path) -> Task:
    meta = json.loads((task_dir / "task.json").read_text())
    required = {"id", "category", "kind", "prompt", "entry_file", "function_name", "timeout_sec"}
    missing = required - meta.keys()
    if missing:
        raise ValueError(f"{task_dir}: task.json missing keys {missing}")
    return Task(
        id=meta["id"],
        category=meta["category"],
        kind=meta["kind"],
        prompt=meta["prompt"],
        entry_file=meta["entry_file"],
        function_name=meta["function_name"],
        timeout_sec=int(meta["timeout_sec"]),
        dir=task_dir,
    )


def load_tasks(tasks_root: Path) -> list[Task]:
    """Load every task under tasks_root, sorted by id for reproducible ordering."""
    task_dirs = sorted(p for p in tasks_root.iterdir() if p.is_dir() and (p / "task.json").exists())
    if not task_dirs:
        raise ValueError(f"no tasks found under {tasks_root}")
    return [load_task(d) for d in task_dirs]
