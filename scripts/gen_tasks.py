"""Generates the tasks/ directory: the hand-built task suite for solverate.

This is a one-time authoring script, not something the harness runs. It
exists so the 16 tasks (starter code, held-out tests, metadata) are defined
in one reviewable place instead of 48 hand-edited files. Run it again after
editing TASKS below to regenerate tasks/ from scratch.

    python scripts/gen_tasks.py
"""
from __future__ import annotations

import json
from pathlib import Path
from textwrap import dedent

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "tasks"


def task(
    id: str,
    category: str,
    kind: str,
    prompt: str,
    function_name: str,
    starter: str,
    tests: str,
    timeout_sec: int = 20,
) -> dict:
    return dict(
        id=id,
        category=category,
        kind=kind,
        prompt=prompt,
        entry_file="solution.py",
        function_name=function_name,
        timeout_sec=timeout_sec,
        starter=dedent(starter).lstrip("\n"),
        tests=dedent(tests).lstrip("\n"),
    )


TASKS: list[dict] = [
    task(
        id="string_reverse_words",
        category="strings",
        kind="fix",
        prompt=(
            "reverse_words(s) should return the words of s in reverse order, "
            "joined by single spaces, with any leading/trailing/duplicate "
            "whitespace collapsed. It currently just reverses the raw "
            "characters, which is wrong. Fix it."
        ),
        function_name="reverse_words",
        starter="""
            def reverse_words(s: str) -> str:
                return s[::-1]
        """,
        tests="""
            from solution import reverse_words


            def test_basic():
                assert reverse_words("the sky is blue") == "blue is sky the"


            def test_extra_whitespace():
                assert reverse_words("  hello   world  ") == "world hello"


            def test_single_word():
                assert reverse_words("hello") == "hello"


            def test_empty():
                assert reverse_words("") == ""


            def test_empty_after_strip():
                assert reverse_words("   ") == ""
        """,
    ),
    task(
        id="list_flatten",
        category="lists",
        kind="implement",
        prompt=(
            "Implement flatten(nested) which takes an arbitrarily nested "
            "list of ints (lists inside lists inside lists, any depth) and "
            "returns a single flat list of the ints in original order."
        ),
        function_name="flatten",
        starter="""
            def flatten(nested: list) -> list:
                raise NotImplementedError
        """,
        tests="""
            from solution import flatten


            def test_simple_nesting():
                assert flatten([1, [2, 3], [4, [5, 6]]]) == [1, 2, 3, 4, 5, 6]


            def test_already_flat():
                assert flatten([1, 2, 3]) == [1, 2, 3]


            def test_empty():
                assert flatten([]) == []


            def test_deep_nesting():
                assert flatten([[1, [2, [3, [4]]]]]) == [1, 2, 3, 4]


            def test_empty_sublists():
                assert flatten([1, [], [2, []], 3]) == [1, 2, 3]
        """,
    ),
    task(
        id="fibonacci_memo",
        category="recursion",
        kind="fix",
        prompt=(
            "fib(n) should return the nth Fibonacci number (fib(0)=0, "
            "fib(1)=1, fib(n)=fib(n-1)+fib(n-2)), memoized so it's fast for "
            "n up to a few hundred. It currently gives the wrong answer for "
            "n >= 2. Fix it, keep it memoized."
        ),
        function_name="fib",
        starter="""
            _memo = {0: 0, 1: 1}


            def fib(n: int) -> int:
                if n in _memo:
                    return _memo[n]
                # bug: should combine fib(n-1) and fib(n-2), not double fib(n-1)
                result = fib(n - 1) + fib(n - 1)
                _memo[n] = result
                return result
        """,
        tests="""
            from solution import fib


            def test_base_cases():
                assert fib(0) == 0
                assert fib(1) == 1


            def test_small_values():
                assert fib(2) == 1
                assert fib(3) == 2
                assert fib(5) == 5


            def test_larger_value():
                assert fib(10) == 55
                assert fib(20) == 6765


            def test_memoized_fast_for_large_n():
                # would blow the recursion budget / take forever if not memoized
                assert fib(200) == 280571172992510140037611932413038677189525
        """,
        timeout_sec=25,
    ),
    task(
        id="is_palindrome",
        category="strings",
        kind="implement",
        prompt=(
            "Implement is_palindrome(s) returning True if s reads the same "
            "forwards and backwards, ignoring case, spaces, and punctuation "
            "(consider only alphanumeric characters)."
        ),
        function_name="is_palindrome",
        starter="""
            def is_palindrome(s: str) -> bool:
                raise NotImplementedError
        """,
        tests="""
            from solution import is_palindrome


            def test_sentence_with_punctuation():
                assert is_palindrome("A man a plan a canal Panama") is True


            def test_not_palindrome():
                assert is_palindrome("hello") is False


            def test_empty_string():
                assert is_palindrome("") is True


            def test_with_quotes_and_spaces():
                assert is_palindrome("No 'x' in Nixon") is True


            def test_single_char():
                assert is_palindrome("a") is True
        """,
    ),
    task(
        id="two_sum",
        category="arrays",
        kind="fix",
        prompt=(
            "two_sum(nums, target) should return a tuple (i, j) of two "
            "distinct indices such that nums[i] + nums[j] == target (i < j). "
            "Assume exactly one valid answer exists. It currently can return "
            "the same index twice or the wrong pair. Fix it."
        ),
        function_name="two_sum",
        starter="""
            def two_sum(nums: list[int], target: int) -> tuple[int, int]:
                # bug: checks whether the current value itself has been seen
                # before (only catches nums[i] == nums[j]), instead of
                # checking whether the complement (target - n) has been seen
                seen = {}
                for i, n in enumerate(nums):
                    if n in seen:
                        return (seen[n], i)
                    seen[n] = i
                return None
        """,
        tests="""
            from solution import two_sum


            def test_basic():
                result = two_sum([2, 7, 11, 15], 9)
                assert tuple(sorted(result)) == (0, 1)


            def test_middle_pair():
                result = two_sum([3, 2, 4], 6)
                assert tuple(sorted(result)) == (1, 2)


            def test_duplicate_values():
                result = two_sum([3, 3], 6)
                assert tuple(sorted(result)) == (0, 1)


            def test_indices_distinct():
                i, j = two_sum([1, 5, 3, 7], 10)
                assert i != j
                assert {i, j} == {2, 3}
        """,
    ),
    task(
        id="binary_search",
        category="search",
        kind="implement",
        prompt=(
            "Implement binary_search(arr, target) on a list sorted in "
            "ascending order. Return the index of target if present, else -1. "
            "Must run in O(log n), not a linear scan."
        ),
        function_name="binary_search",
        starter="""
            def binary_search(arr: list[int], target: int) -> int:
                raise NotImplementedError
        """,
        tests="""
            from solution import binary_search


            def test_found_middle():
                assert binary_search([1, 3, 5, 7, 9, 11], 7) == 3


            def test_found_first():
                assert binary_search([1, 3, 5, 7, 9, 11], 1) == 0


            def test_found_last():
                assert binary_search([1, 3, 5, 7, 9, 11], 11) == 5


            def test_not_found():
                assert binary_search([1, 3, 5, 7, 9, 11], 4) == -1


            def test_empty_array():
                assert binary_search([], 5) == -1


            def test_single_element():
                assert binary_search([5], 5) == 0
                assert binary_search([5], 3) == -1
        """,
    ),
    task(
        id="merge_intervals",
        category="arrays",
        kind="fix",
        prompt=(
            "merge_intervals(intervals) takes a list of [start, end] pairs "
            "and returns a list of merged, non-overlapping intervals sorted "
            "by start. It currently doesn't sort first, so it produces wrong "
            "results on unsorted input. Fix it."
        ),
        function_name="merge_intervals",
        starter="""
            def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:
                if not intervals:
                    return []
                # bug: merges in input order without sorting by start first
                merged = [list(intervals[0])]
                for start, end in intervals[1:]:
                    last = merged[-1]
                    if start <= last[1]:
                        last[1] = max(last[1], end)
                    else:
                        merged.append([start, end])
                return merged
        """,
        tests="""
            from solution import merge_intervals


            def test_already_sorted():
                assert merge_intervals([[1, 3], [2, 6], [8, 10], [15, 18]]) == [
                    [1, 6],
                    [8, 10],
                    [15, 18],
                ]


            def test_touching_intervals_merge():
                assert merge_intervals([[1, 4], [4, 5]]) == [[1, 5]]


            def test_unsorted_input():
                assert merge_intervals([[8, 10], [1, 3], [2, 6], [15, 18]]) == [
                    [1, 6],
                    [8, 10],
                    [15, 18],
                ]


            def test_empty():
                assert merge_intervals([]) == []


            def test_single_interval():
                assert merge_intervals([[5, 8]]) == [[5, 8]]
        """,
    ),
    task(
        id="balanced_parens",
        category="strings",
        kind="implement",
        prompt=(
            "Implement is_balanced(s) which returns True if every ( ) [ ] "
            "{ } bracket in s is properly opened, closed, and nested (other "
            "characters are ignored)."
        ),
        function_name="is_balanced",
        starter="""
            def is_balanced(s: str) -> bool:
                raise NotImplementedError
        """,
        tests="""
            from solution import is_balanced


            def test_simple_balanced():
                assert is_balanced("()") is True
                assert is_balanced("([]{})") is True


            def test_unbalanced():
                assert is_balanced("(]") is False
                assert is_balanced("([)]") is False


            def test_with_other_characters():
                assert is_balanced("foo(bar[baz]{qux})") is True


            def test_unclosed():
                assert is_balanced("(()") is False


            def test_empty():
                assert is_balanced("") is True


            def test_no_brackets():
                assert is_balanced("hello world") is True
        """,
    ),
    task(
        id="run_length_encode",
        category="strings",
        kind="implement",
        prompt=(
            "Implement encode(s) doing run-length encoding: each maximal run "
            "of a repeated character becomes '<count><char>'. "
            "encode('aaabbc') == '3a2b1c'. encode('') == ''. "
            "Every character gets an explicit count, including runs of 1."
        ),
        function_name="encode",
        starter="""
            def encode(s: str) -> str:
                raise NotImplementedError
        """,
        tests="""
            from solution import encode


            def test_basic():
                assert encode("aaabbc") == "3a2b1c"


            def test_no_repeats():
                assert encode("abc") == "1a1b1c"


            def test_empty():
                assert encode("") == ""


            def test_single_run():
                assert encode("aaaa") == "4a"


            def test_single_char():
                assert encode("z") == "1z"
        """,
    ),
    task(
        id="quicksort",
        category="sorting",
        kind="fix",
        prompt=(
            "quicksort(arr) should return a new list with arr's elements in "
            "ascending order. The current partition step has a bug that "
            "produces incorrectly ordered output for some inputs (in "
            "particular ones with duplicate values). Fix it."
        ),
        function_name="quicksort",
        starter="""
            def quicksort(arr: list[int]) -> list[int]:
                if len(arr) <= 1:
                    return list(arr)
                pivot = arr[0]
                # bug: uses strict < / > so values equal to the pivot are
                # silently dropped from both partitions
                less = [x for x in arr[1:] if x < pivot]
                greater = [x for x in arr[1:] if x > pivot]
                return quicksort(less) + [pivot] + quicksort(greater)
        """,
        tests="""
            from solution import quicksort


            def test_basic():
                assert quicksort([3, 1, 2]) == [1, 2, 3]


            def test_with_duplicates():
                assert quicksort([5, 3, 5, 1, 3, 5]) == [1, 3, 3, 5, 5, 5]


            def test_already_sorted():
                assert quicksort([1, 2, 3, 4]) == [1, 2, 3, 4]


            def test_reverse_sorted():
                assert quicksort([5, 4, 3, 2, 1]) == [1, 2, 3, 4, 5]


            def test_empty_and_single():
                assert quicksort([]) == []
                assert quicksort([1]) == [1]


            def test_all_same():
                assert quicksort([2, 2, 2]) == [2, 2, 2]
        """,
    ),
    task(
        id="gcd_lcm",
        category="math",
        kind="implement",
        prompt=(
            "Implement gcd_lcm(a, b) for positive integers a, b, returning a "
            "tuple (gcd, lcm) of their greatest common divisor and least "
            "common multiple."
        ),
        function_name="gcd_lcm",
        starter="""
            def gcd_lcm(a: int, b: int) -> tuple[int, int]:
                raise NotImplementedError
        """,
        tests="""
            from solution import gcd_lcm


            def test_basic():
                assert gcd_lcm(12, 18) == (6, 36)


            def test_coprime():
                assert gcd_lcm(7, 13) == (1, 91)


            def test_one_divides_other():
                assert gcd_lcm(4, 8) == (4, 8)


            def test_equal_values():
                assert gcd_lcm(9, 9) == (9, 9)


            def test_with_one():
                assert gcd_lcm(1, 5) == (1, 5)
        """,
    ),
    task(
        id="dedupe_preserve_order",
        category="lists",
        kind="fix",
        prompt=(
            "dedupe(items) should return a new list with duplicate elements "
            "removed, keeping only the first occurrence of each, in original "
            "order. It currently uses set() which loses ordering. Fix it "
            "without changing the input list."
        ),
        function_name="dedupe",
        starter="""
            def dedupe(items: list) -> list:
                # bug: only keeps items that appear exactly once, dropping
                # every element that had a duplicate instead of keeping its
                # first occurrence
                return [item for item in items if items.count(item) == 1]
        """,
        tests="""
            from solution import dedupe


            def test_basic():
                assert dedupe([4, 2, 2, 3, 1, 4]) == [4, 2, 3, 1]


            def test_no_duplicates():
                assert dedupe([1, 2, 3]) == [1, 2, 3]


            def test_empty():
                assert dedupe([]) == []


            def test_strings():
                assert dedupe(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]


            def test_input_not_mutated():
                original = [3, 1, 3, 2]
                dedupe(original)
                assert original == [3, 1, 3, 2]
        """,
    ),
    task(
        id="matrix_transpose",
        category="matrices",
        kind="implement",
        prompt=(
            "Implement transpose(matrix) for a rectangular list-of-lists "
            "matrix (rows may have different lengths from columns, i.e. not "
            "necessarily square), returning its transpose."
        ),
        function_name="transpose",
        starter="""
            def transpose(matrix: list[list[int]]) -> list[list[int]]:
                raise NotImplementedError
        """,
        tests="""
            from solution import transpose


            def test_square():
                assert transpose([[1, 2], [3, 4]]) == [[1, 3], [2, 4]]


            def test_rectangular():
                assert transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]


            def test_single_row():
                assert transpose([[1, 2, 3]]) == [[1], [2], [3]]


            def test_single_column():
                assert transpose([[1], [2], [3]]) == [[1, 2, 3]]


            def test_empty():
                assert transpose([]) == []
        """,
    ),
    task(
        id="word_count",
        category="strings",
        kind="implement",
        prompt=(
            "Implement word_count(text) returning a dict mapping each word "
            "(lowercased, punctuation stripped) to how many times it occurs "
            "in text. Words are separated by whitespace."
        ),
        function_name="word_count",
        starter="""
            def word_count(text: str) -> dict:
                raise NotImplementedError
        """,
        tests="""
            from solution import word_count


            def test_basic():
                assert word_count("the cat sat on the mat") == {
                    "the": 2,
                    "cat": 1,
                    "sat": 1,
                    "on": 1,
                    "mat": 1,
                }


            def test_case_insensitive():
                assert word_count("Cat cat CAT") == {"cat": 3}


            def test_punctuation_stripped():
                assert word_count("Hello, world! Hello again.") == {
                    "hello": 2,
                    "world": 1,
                    "again": 1,
                }


            def test_empty():
                assert word_count("") == {}
        """,
    ),
    task(
        id="caesar_cipher",
        category="strings",
        kind="fix",
        prompt=(
            "caesar_encrypt(s, shift) should shift each letter of s by "
            "`shift` positions in the alphabet, wrapping around (so 'z' "
            "shifted by 1 becomes 'a'), preserving case, and leaving "
            "non-letter characters unchanged. It currently doesn't wrap "
            "around the alphabet. Fix it."
        ),
        function_name="caesar_encrypt",
        starter="""
            def caesar_encrypt(s: str, shift: int) -> str:
                result = []
                for ch in s:
                    if ch.isalpha():
                        base = ord('A') if ch.isupper() else ord('a')
                        # bug: no modulo 26, so shifting past 'z'/'Z' produces
                        # characters outside the alphabet instead of wrapping
                        result.append(chr(ord(ch) + shift))
                    else:
                        result.append(ch)
                return "".join(result)
        """,
        tests="""
            from solution import caesar_encrypt


            def test_basic_shift():
                assert caesar_encrypt("abc", 1) == "bcd"


            def test_wraps_lowercase():
                assert caesar_encrypt("xyz", 3) == "abc"


            def test_wraps_uppercase():
                assert caesar_encrypt("XYZ", 3) == "ABC"


            def test_preserves_non_letters():
                assert caesar_encrypt("Hello, World!", 5) == "Mjqqt, Btwqi!"


            def test_zero_shift():
                assert caesar_encrypt("abc", 0) == "abc"


            def test_large_shift_wraps_multiple_times():
                assert caesar_encrypt("a", 26) == "a"
                assert caesar_encrypt("a", 27) == "b"
        """,
    ),
    task(
        id="anagram_groups",
        category="strings",
        kind="implement",
        prompt=(
            "Implement group_anagrams(words) which groups the strings in "
            "words into lists of anagrams of each other. The order of "
            "groups and the order of words within a group does not matter."
        ),
        function_name="group_anagrams",
        starter="""
            def group_anagrams(words: list[str]) -> list[list[str]]:
                raise NotImplementedError
        """,
        tests="""
            from solution import group_anagrams


            def _canonical(groups):
                return sorted(tuple(sorted(g)) for g in groups)


            def test_basic():
                result = group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"])
                expected = [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]
                assert _canonical(result) == _canonical(expected)


            def test_empty_list():
                assert group_anagrams([]) == []


            def test_no_anagrams():
                result = group_anagrams(["abc", "def"])
                assert _canonical(result) == _canonical([["abc"], ["def"]])


            def test_all_same_word():
                result = group_anagrams(["aa", "aa"])
                assert _canonical(result) == _canonical([["aa", "aa"]])
        """,
    ),
]


def main() -> None:
    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    ids = [t["id"] for t in TASKS]
    assert len(ids) == len(set(ids)), "duplicate task ids"

    for t in TASKS:
        task_dir = TASKS_DIR / t["id"]
        (task_dir / "tests").mkdir(parents=True, exist_ok=True)

        meta = {
            "id": t["id"],
            "category": t["category"],
            "kind": t["kind"],
            "prompt": t["prompt"],
            "entry_file": "solution.py",
            "function_name": t["function_name"],
            "timeout_sec": t["timeout_sec"],
        }
        (task_dir / "task.json").write_text(json.dumps(meta, indent=2) + "\n")
        (task_dir / "solution.py").write_text(t["starter"])
        (task_dir / "tests" / "test_solution.py").write_text(t["tests"])

    print(f"wrote {len(TASKS)} tasks to {TASKS_DIR}")


if __name__ == "__main__":
    main()
