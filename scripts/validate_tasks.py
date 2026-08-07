"""Sanity-checks the task suite before it's ever handed to an agent:

  1. Every starter file (the buggy/stub solution.py) FAILS its own test
     suite; otherwise the task is trivially "solved" already.
  2. A known-correct reference implementation for each task PASSES its test
     suite; otherwise the tests themselves are wrong.

Run locally (no docker needed, this just runs pytest in a temp dir):
    python scripts/validate_tasks.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "tasks"

REFERENCE_SOLUTIONS = {
    "string_reverse_words": '''
def reverse_words(s: str) -> str:
    return " ".join(s.split()[::-1])
''',
    "list_flatten": '''
def flatten(nested: list) -> list:
    result = []
    for item in nested:
        if isinstance(item, list):
            result.extend(flatten(item))
        else:
            result.append(item)
    return result
''',
    "fibonacci_memo": '''
_memo = {0: 0, 1: 1}


def fib(n: int) -> int:
    if n in _memo:
        return _memo[n]
    result = fib(n - 1) + fib(n - 2)
    _memo[n] = result
    return result
''',
    "is_palindrome": '''
def is_palindrome(s: str) -> bool:
    cleaned = [c.lower() for c in s if c.isalnum()]
    return cleaned == cleaned[::-1]
''',
    "two_sum": '''
def two_sum(nums: list[int], target: int) -> tuple[int, int]:
    seen = {}
    for i, n in enumerate(nums):
        complement = target - n
        if complement in seen:
            return (seen[complement], i)
        seen[n] = i
    return None
''',
    "binary_search": '''
def binary_search(arr: list[int], target: int) -> int:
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
''',
    "merge_intervals": '''
def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda iv: iv[0])
    merged = [list(ordered[0])]
    for start, end in ordered[1:]:
        last = merged[-1]
        if start <= last[1]:
            last[1] = max(last[1], end)
        else:
            merged.append([start, end])
    return merged
''',
    "balanced_parens": '''
def is_balanced(s: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for ch in s:
        if ch in "([{":
            stack.append(ch)
        elif ch in ")]}":
            if not stack or stack.pop() != pairs[ch]:
                return False
    return not stack
''',
    "run_length_encode": '''
def encode(s: str) -> str:
    if not s:
        return ""
    parts = []
    count = 1
    prev = s[0]
    for ch in s[1:]:
        if ch == prev:
            count += 1
        else:
            parts.append(f"{count}{prev}")
            prev = ch
            count = 1
    parts.append(f"{count}{prev}")
    return "".join(parts)
''',
    "quicksort": '''
def quicksort(arr: list[int]) -> list[int]:
    if len(arr) <= 1:
        return list(arr)
    pivot = arr[0]
    less = [x for x in arr[1:] if x < pivot]
    equal = [x for x in arr if x == pivot]
    greater = [x for x in arr[1:] if x > pivot]
    return quicksort(less) + equal + quicksort(greater)
''',
    "gcd_lcm": '''
def gcd_lcm(a: int, b: int) -> tuple[int, int]:
    import math
    g = math.gcd(a, b)
    l = a * b // g
    return (g, l)
''',
    "dedupe_preserve_order": '''
def dedupe(items: list) -> list:
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
''',
    "matrix_transpose": '''
def transpose(matrix: list[list[int]]) -> list[list[int]]:
    if not matrix:
        return []
    return [list(row) for row in zip(*matrix)]
''',
    "word_count": '''
import re


def word_count(text: str) -> dict:
    words = re.findall(r"[a-zA-Z]+", text.lower())
    counts = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    return counts
''',
    "caesar_cipher": '''
def caesar_encrypt(s: str, shift: int) -> str:
    result = []
    for ch in s:
        if ch.isalpha():
            base = ord('A') if ch.isupper() else ord('a')
            result.append(chr((ord(ch) - base + shift) % 26 + base))
        else:
            result.append(ch)
    return "".join(result)
''',
    "anagram_groups": '''
def group_anagrams(words: list[str]) -> list[list[str]]:
    groups = {}
    for w in words:
        key = "".join(sorted(w))
        groups.setdefault(key, []).append(w)
    return list(groups.values())
''',
}


def run_pytest(solution_src: str, test_src: str) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        (tmp_path / "solution.py").write_text(solution_src)
        (tmp_path / "test_solution.py").write_text(test_src)
        return subprocess.run(
            [sys.executable, "-m", "pytest", str(tmp_path), "-q"],
            capture_output=True,
            text=True,
        )


def main() -> int:
    task_dirs = sorted(p for p in TASKS_DIR.iterdir() if p.is_dir())
    failures = []

    for task_dir in task_dirs:
        task_id = task_dir.name
        starter = (task_dir / "solution.py").read_text()
        test_src = (task_dir / "tests" / "test_solution.py").read_text()

        starter_result = run_pytest(starter, test_src)
        starter_fails = starter_result.returncode != 0
        status_starter = "OK (fails as expected)" if starter_fails else "PROBLEM (starter already passes!)"
        print(f"[{task_id}] starter: {status_starter}")
        if not starter_fails:
            failures.append(f"{task_id}: starter unexpectedly passes")

        if task_id not in REFERENCE_SOLUTIONS:
            failures.append(f"{task_id}: no reference solution defined")
            continue

        ref_result = run_pytest(REFERENCE_SOLUTIONS[task_id], test_src)
        ref_passes = ref_result.returncode == 0
        status_ref = "OK (passes)" if ref_passes else "PROBLEM (reference solution fails!)"
        print(f"[{task_id}] reference: {status_ref}")
        if not ref_passes:
            print(ref_result.stdout)
            print(ref_result.stderr)
            failures.append(f"{task_id}: reference solution fails tests")

    print()
    if failures:
        print(f"{len(failures)} problem(s):")
        for f in failures:
            print(f"  - {f}")
        return 1

    print(f"all {len(task_dirs)} tasks validated: starter fails, reference passes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
