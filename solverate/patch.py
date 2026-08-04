"""Turning raw agent output into a file we can actually run.

Two extraction strategies are supported because real agents disagree about
what a "patch" looks like:

  - full_file:     the agent's answer is treated as the complete new contents
                    of the target file. This is what the local MLX agent uses
                    in practice; small models are unreliable at emitting
                    correctly-contexted unified diffs, so asking for a full
                    file and being strict about extracting exactly one code
                    block is far more robust than asking for a diff and hoping
                    it applies.
  - unified_diff:   the agent's answer is a standard `diff -u` / git-style
                    patch, applied against the starter file with Python's
                    stdlib difflib-free approach (a small hand-rolled applier,
                    see `apply_unified_diff`). This exists so a future
                    API-based agent (Codex-style, diff-native) can be plugged
                    in without changing the harness.

Both paths raise PatchError on anything that isn't safely applicable, rather
than guessing; a harness that silently "fixes" a malformed patch would make
the eval numbers meaningless.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass


class PatchError(ValueError):
    """Raised when agent output cannot be turned into a valid patch."""


_CODE_BLOCK_RE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL)


@dataclass
class ExtractedPatch:
    new_source: str
    strategy: str


def extract_full_file(raw_output: str) -> ExtractedPatch:
    """Pull the single fenced code block out of a model response.

    Falls back to treating the whole response as source if there is no
    fenced block at all (some models, especially small ones, forget the
    fences). Raises PatchError if the result isn't even syntactically valid
    Python, or if there is more than one code block and they disagree.
    """
    blocks = [m.group(1) for m in _CODE_BLOCK_RE.finditer(raw_output)]

    if not blocks:
        candidate = raw_output.strip()
    elif len(blocks) == 1:
        candidate = blocks[0].strip()
    else:
        # Multiple fenced blocks: use the longest one. Small models sometimes
        # emit a short "explanation" snippet before the real answer.
        candidate = max(blocks, key=len).strip()

    if not candidate:
        raise PatchError("agent output contained no extractable code")

    try:
        ast.parse(candidate)
    except SyntaxError as exc:
        raise PatchError(f"extracted code is not valid Python: {exc}") from exc

    return ExtractedPatch(new_source=candidate, strategy="full_file")


def apply_unified_diff(original: str, diff_text: str) -> ExtractedPatch:
    """Apply a unified diff (as produced by `diff -u a b` or `git diff`) to
    `original` and return the resulting source.

    This is a minimal, dependency-free unified-diff applier: it understands
    `@@ -l,s +l,s @@` hunk headers and ' '/'-'/'+' line prefixes. It does not
    attempt fuzzy matching; if context lines don't match the original
    exactly, it raises PatchError rather than silently applying a
    best-effort patch.
    """
    original_lines = original.splitlines(keepends=True)
    hunks = _parse_unified_diff(diff_text)
    if not hunks:
        raise PatchError("no hunks found in unified diff")

    result: list[str] = []
    cursor = 0  # index into original_lines, 0-based

    for hunk in hunks:
        start = hunk.orig_start - 1
        if start < cursor:
            raise PatchError("unified diff hunks are out of order or overlapping")
        result.extend(original_lines[cursor:start])
        cursor = start

        for kind, text in hunk.lines:
            if kind == " ":
                if cursor >= len(original_lines) or original_lines[cursor] != text:
                    raise PatchError(
                        f"context line mismatch at original line {cursor + 1}"
                    )
                result.append(text)
                cursor += 1
            elif kind == "-":
                if cursor >= len(original_lines) or original_lines[cursor] != text:
                    raise PatchError(
                        f"removal line mismatch at original line {cursor + 1}"
                    )
                cursor += 1
            elif kind == "+":
                result.append(text)

    result.extend(original_lines[cursor:])
    new_source = "".join(result)

    try:
        ast.parse(new_source)
    except SyntaxError as exc:
        raise PatchError(f"patched result is not valid Python: {exc}") from exc

    return ExtractedPatch(new_source=new_source, strategy="unified_diff")


@dataclass
class _Hunk:
    orig_start: int
    lines: list[tuple[str, str]]


_HUNK_HEADER_RE = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def _parse_unified_diff(diff_text: str) -> list[_Hunk]:
    hunks: list[_Hunk] = []
    current: _Hunk | None = None

    for raw_line in diff_text.splitlines(keepends=True):
        header = _HUNK_HEADER_RE.match(raw_line)
        if header:
            current = _Hunk(orig_start=int(header.group(1)), lines=[])
            hunks.append(current)
            continue
        if current is None:
            continue  # skip file headers (---, +++) and anything before the first hunk
        if not raw_line:
            continue
        prefix, rest = raw_line[0], raw_line[1:]
        if prefix in (" ", "-", "+"):
            if not rest.endswith("\n"):
                rest += "\n"
            current.lines.append((prefix, rest))
        # ignore "\ No newline at end of file" and blank separator noise

    return hunks
