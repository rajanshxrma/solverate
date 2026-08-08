import pytest

from solverate.patch import PatchError, apply_unified_diff, extract_full_file


class TestExtractFullFile:
    def test_single_fenced_block(self):
        raw = "Here is the fix:\n```python\ndef f():\n    return 1\n```\nDone."
        result = extract_full_file(raw)
        assert result.strategy == "full_file"
        assert "def f():" in result.new_source
        assert "Here is the fix" not in result.new_source

    def test_no_fence_falls_back_to_whole_output(self):
        raw = "def f():\n    return 1\n"
        result = extract_full_file(raw)
        assert result.new_source.strip() == raw.strip()

    def test_multiple_blocks_picks_longest(self):
        raw = (
            "```python\nx = 1\n```\n"
            "some prose in between\n"
            "```python\ndef f():\n    return 1\n\n\ndef g():\n    return 2\n```\n"
        )
        result = extract_full_file(raw)
        assert "def g()" in result.new_source

    def test_invalid_python_raises(self):
        raw = "```python\ndef f(:\n    return\n```"
        with pytest.raises(PatchError):
            extract_full_file(raw)

    def test_empty_output_raises(self):
        with pytest.raises(PatchError):
            extract_full_file("")

    def test_empty_code_block_raises(self):
        with pytest.raises(PatchError):
            extract_full_file("```python\n\n```")


class TestApplyUnifiedDiff:
    ORIGINAL = "def add(a, b):\n    return a - b\n"

    def test_simple_hunk_applies(self):
        diff = (
            "--- a/solution.py\n"
            "+++ b/solution.py\n"
            "@@ -1,2 +1,2 @@\n"
            " def add(a, b):\n"
            "-    return a - b\n"
            "+    return a + b\n"
        )
        result = apply_unified_diff(self.ORIGINAL, diff)
        assert result.strategy == "unified_diff"
        assert "return a + b" in result.new_source
        assert "return a - b" not in result.new_source

    def test_context_mismatch_raises(self):
        diff = (
            "@@ -1,2 +1,2 @@\n"
            " def add(a, b):\n"
            "-    return a * b\n"  # doesn't match ORIGINAL's "return a - b"
            "+    return a + b\n"
        )
        with pytest.raises(PatchError):
            apply_unified_diff(self.ORIGINAL, diff)

    def test_no_hunks_raises(self):
        with pytest.raises(PatchError):
            apply_unified_diff(self.ORIGINAL, "not a diff at all")

    def test_result_must_be_valid_python(self):
        diff = (
            "@@ -1,2 +1,2 @@\n"
            " def add(a, b):\n"
            "-    return a - b\n"
            "+    return a +\n"  # syntax error
        )
        with pytest.raises(PatchError):
            apply_unified_diff(self.ORIGINAL, diff)

    def test_pure_insertion(self):
        original = "def add(a, b):\n    return a + b\n"
        diff = (
            "@@ -1,2 +1,3 @@\n"
            " def add(a, b):\n"
            "+    # sums two numbers\n"
            "     return a + b\n"
        )
        result = apply_unified_diff(original, diff)
        assert "# sums two numbers" in result.new_source
        assert "return a + b" in result.new_source
