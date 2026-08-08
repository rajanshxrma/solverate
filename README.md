# solverate

A lightweight coding-agent evaluation harness that scores LLM code patches inside locked-down Docker containers against held-out `pytest` suites. Designed in the shape of SWE-bench-style harnesses, scoped to run end-to-end with a local 4-bit MLX model in ~78 seconds on a 16 GB Apple Silicon laptop.

## Motivation

Evaluating code-generating agents safely requires executing untrusted model patches against ground-truth tests without exposing host files or outbound network access. `solverate` implements that execution and scoring pipeline end-to-end:

- A 16-task Python suite (`implement` from spec and `fix` logic bugs) where held-out `pytest` files never enter the model prompt.
- An AST-validated patch extractor (`solverate/patch.py`) supporting full-file code block extraction and unified diffs.
- A container sandbox (`solverate/sandbox.py`) using `docker cp` file injection (no host bind mounts), `network_disabled=True`, non-root execution, `cap_drop=["ALL"]`, PID/memory caps, and hard wall-clock timeouts.
- A provider-agnostic `Agent` interface (`solverate/agents/base.py`), benchmarked locally with `Qwen2.5-Coder-1.5B-Instruct-4bit` via [`mlx-lm`](https://github.com/ml-explore/mlx-lm) across single-shot and self-correction retry runs.

## Quickstart

Requires Python 3.10+, a running Docker daemon, and (for the local MLX agent) Apple Silicon.

```bash
git clone https://github.com/rajanshxrma/solverate
cd solverate

python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,mlx]"

# 1. Build the isolated pytest sandbox image
docker compose build sandbox

# 2. Pre-flight check: verify every starter fails and every reference solution passes
python scripts/validate_tasks.py

# 3. Run unit, Docker integration, and end-to-end harness tests (28 tests, no model weights required)
pytest tests/ -v

# 4. Run the local MLX evaluation across all 16 tasks with 1 self-correction retry
python -m solverate.cli --tasks tasks --out results/report.json --max-attempts 2
```

First execution downloads `mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit` (~0.9 GB) from Hugging Face Hub and caches it locally.

## Task Suite (`tasks/`)

16 tasks across 8 categories: strings (7), arrays (2), lists (2), matrices (1), math (1), recursion (1), search (1), and sorting (1). Each task folder contains:

- `task.json`: task ID, category, kind (`implement` or `fix`), prompt, entry filename, and timeout budget.
- `solution.py`: starter file shown to the agent (either a `NotImplementedError` stub or a buggy implementation containing a concrete logic defect such as an off-by-one bound, missing modulo wrap, or unsorted-input assumption).
- `tests/test_solution.py`: held-out `pytest` suite copied into the container only at scoring time.

`scripts/gen_tasks.py` defines all tasks and reference solutions in one place, and `scripts/validate_tasks.py` enforces that every starter fails its test suite while every reference implementation passes.

## Benchmark Results & Retry Ablation

Measured from `results/report.json` (`mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit`, `temperature=0.2`, `max_tokens=768`, ~78s wall-clock on M1 including model load):

| Configuration | Solved / Total | Solve Rate |
|---|---|---|
| Attempt 1 only | 11 / 16 | 68.75% |
| Attempt 1 + 1 self-correction retry | 13 / 16 | 81.25% |

**Breakdown by category (with 1 retry):**

| Category | Solved / Total |
|---|---|
| strings | 6 / 7 |
| arrays | 2 / 2 |
| matrices | 1 / 1 |
| sorting | 1 / 1 |
| search | 1 / 1 |
| recursion | 1 / 1 |
| lists | 1 / 2 |
| math | 0 / 1 |

**Breakdown by task kind:** `implement` 7 / 9, `fix` 6 / 7.

## Development & CI

```bash
pytest tests/ -v
```

## License

MIT. See [LICENSE](LICENSE).
