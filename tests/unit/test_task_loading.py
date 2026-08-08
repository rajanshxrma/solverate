import json

import pytest

from solverate.task import load_task, load_tasks


def _tasks_root():
    from pathlib import Path

    return Path(__file__).resolve().parent.parent.parent / "tasks"


def test_load_all_shipped_tasks():
    tasks = load_tasks(_tasks_root())
    assert len(tasks) == 16
    ids = [t.id for t in tasks]
    assert len(ids) == len(set(ids)), "task ids must be unique"
    assert ids == sorted(ids), "load_tasks must return tasks in sorted order"


def test_each_task_has_readable_starter_and_tests():
    tasks = load_tasks(_tasks_root())
    for t in tasks:
        assert t.starter_code().strip(), f"{t.id} has empty starter code"
        assert "def test_" in t.test_code(), f"{t.id} tests don't look like pytest tests"
        assert t.kind in ("implement", "fix")
        assert t.timeout_sec > 0


def test_load_task_missing_key_raises(tmp_path):
    task_dir = tmp_path / "broken_task"
    (task_dir / "tests").mkdir(parents=True)
    (task_dir / "task.json").write_text(json.dumps({"id": "broken_task"}))
    (task_dir / "solution.py").write_text("x = 1\n")
    (task_dir / "tests" / "test_solution.py").write_text("def test_x(): pass\n")

    with pytest.raises(ValueError):
        load_task(task_dir)


def test_load_tasks_empty_dir_raises(tmp_path):
    empty = tmp_path / "empty_tasks"
    empty.mkdir()
    with pytest.raises(ValueError):
        load_tasks(empty)
