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

### What Self-Correction Rescued (and Where It Failed)

When Attempt 1 fails, `solverate/harness.py` feeds the last 2,000 characters of real sandboxed `pytest` stdout back to the agent for Attempt 2. That single feedback loop rescued 2 of the 5 initial failures (`balanced_parens` and `quicksort`, +12.5 percentage points).

Inspecting the 3 tasks that remained unsolved in `results/report.json` highlights three distinct small-model failure modes:

1. **Uninformative traceback loop (`gcd_lcm`)**: On both attempts, the 1.5B model wrote `gcd = gcd_lcm(b, a % b)` inside a function returning a `(gcd, lcm)` tuple, then computed `(a * b) // gcd` on that tuple and hit `TypeError`. Without explicit type hints or decomposition, the raw `TypeError` traceback caused the model to emit the identical bug twice.
2. **Idiom side-effect trap (`dedupe_preserve_order`)**: The model emitted `[item for item in items if item not in seen and seen.add(item)]`. Because `set.add()` returns `None` (falsy), `and` short-circuits every element to `False` and returns `[]`. Attempt 2 repeated the exact one-liner.
3. **Partial recovery masked by binary solve rate (`word_count`)**: Attempt 1 stripped all non-alphanumeric characters including whitespace, collapsing the input into one token. After seeing the `pytest` diff, Attempt 2 switched to `text.lower().split()`, passing 2 of the 3 previously failing assertions but leaving trailing punctuation attached (`"hello," != "hello"`). Binary task pass/fail scores this as 0 despite fixing two test cases.

## Execution Pipeline

```text
task.json + solution.py -> Agent.generate_patch() -> raw model output
                                                            |
                                          solverate/patch.py extracts code
                                          and checks syntax via ast.parse
                                                            |
                                  solverate/sandbox.py creates fresh container:
                                  - injects task + tests via docker cp
                                  - network_disabled=True, non-root user
                                  - cap_drop=["ALL"], 256 MB RAM, 64 PIDs
                                  - enforces wall-clock timeout & removes container
                                                            |
                                            pass/fail + real pytest stdout
                                                            |
                            if failed and attempts < max_attempts:
                              retry with real pytest failure stdout
                                                            |
                                       solverate/scoring.py writes report.json
```

Sandbox guarantees are tested directly against a live Docker daemon in `tests/integration/test_sandbox_docker.py`, including outbound socket rejection (`8.8.8.8:53`), absence of `/Users` host paths inside the container, and container kill/cleanup on a 30-second sleep exceeding a 3-second timeout budget.

## Limitations & Next Steps

- **Model & sample scale**: Results reflect a single 1.5B 4-bit local model on `n = 16` tasks. Comparing 7B+ local weights and hosted API agents via `solverate/agents/base.py` on a 50+ task set is the natural next benchmark expansion.
- **Container boundary**: Standard Docker isolation (`network_disabled`, dropped capabilities, non-root, cgroup limits) protects against accidental host/network access during local evals; multi-tenant untrusted execution at scale would layer gVisor or Firecracker microVMs underneath.
- **Patch format in evals**: Small local models reliably emit full-file fenced blocks rather than exact line-counted unified diffs. `apply_unified_diff` is implemented and unit-tested in `tests/unit/test_patch.py` for larger diff-native models.
- **Single-turn feedback**: Extending `--max-attempts` beyond 2 with structured assertion summaries rather than raw stdout tails would directly test whether small models can escape traps like `gcd_lcm`.

## Development & CI

```bash
pytest tests/unit -v          # patch extraction, task loading, scoring (no Docker required)
pytest tests/integration -v   # live Docker container isolation, timeout, and cleanup checks
pytest tests/e2e -v           # end-to-end harness run in Docker with a deterministic scripted agent
pytest tests/ -v              # full 28-test suite executed in GitHub Actions
```

GitHub Actions (`.github/workflows/ci.yml`) runs the full 28-test `pytest` suite on Ubuntu runners on every push. The sandbox and end-to-end tests use real Docker containers.

If this helped you, starring the repo is the easiest way to help others find it.

## License

MIT. See [LICENSE](LICENSE).
