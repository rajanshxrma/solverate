"""A real local coding agent, backed by mlx-lm on Apple silicon.

This is the "agent under test" for the numbers in results/report.json. It is
deliberately a small model (default: Qwen2.5-Coder-1.5B-Instruct, 4-bit) so
the whole 16-task suite, with a retry pass, finishes in minutes on a 16GB M1
instead of requiring a GPU box. Solve rates here should be read as "what a
small local model can do on this suite", not as a ceiling on what larger or
hosted models could do; see README > Limitations.
"""
from __future__ import annotations

import time
from typing import Optional

from solverate.agents.base import Agent, AgentResponse
from solverate.task import Task

DEFAULT_MODEL = "mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit"

_SYSTEM_PROMPT = (
    "You are a careful Python engineer. You will be given a task description "
    "and a starter file. Respond with ONLY the complete, corrected contents "
    "of the file inside a single ```python code block. Do not include tests, "
    "explanations, or multiple code blocks. Keep the same function name(s)."
)


class MLXAgent(Agent):
    def __init__(self, model_name: str = DEFAULT_MODEL, max_tokens: int = 768, temperature: float = 0.2):
        self._model_name = model_name
        self._max_tokens = max_tokens
        self._temperature = temperature
        self._model = None
        self._tokenizer = None

    @property
    def name(self) -> str:
        return f"mlx:{self._model_name}"

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        # Imported lazily so importing solverate.agents doesn't require mlx
        # to be installed (e.g. when running CI on a non-Apple-silicon
        # runner that only exercises the sandbox/patch/scoring layers).
        from mlx_lm import load

        self._model, self._tokenizer = load(self._model_name)

    def generate_patch(self, task: Task, feedback: Optional[str] = None) -> AgentResponse:
        self._ensure_loaded()
        from mlx_lm import generate
        from mlx_lm.sample_utils import make_sampler

        prompt_text = self._build_prompt(task, feedback)
        messages = [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": prompt_text},
        ]
        prompt = self._tokenizer.apply_chat_template(messages, add_generation_prompt=True)

        sampler = make_sampler(temp=self._temperature)
        t0 = time.time()
        raw_output = generate(
            self._model,
            self._tokenizer,
            prompt=prompt,
            max_tokens=self._max_tokens,
            sampler=sampler,
            verbose=False,
        )
        latency = time.time() - t0

        return AgentResponse(
            raw_output=raw_output,
            model_name=self._model_name,
            latency_sec=latency,
            metadata={"retry": feedback is not None},
        )

    @staticmethod
    def _build_prompt(task: Task, feedback: Optional[str]) -> str:
        parts = [
            f"Task category: {task.category} ({task.kind})",
            f"Task: {task.prompt}",
            "",
            f"Starter file ({task.entry_file}):",
            "```python",
            task.starter_code().rstrip(),
            "```",
        ]
        if feedback:
            parts += [
                "",
                "Your previous attempt failed the real test suite. Here is the "
                "actual pytest output:",
                "```",
                feedback.strip()[-2000:],
                "```",
                "Fix the file so the tests pass.",
            ]
        parts += [
            "",
            f"Respond with the complete corrected contents of {task.entry_file} "
            "in a single python code block.",
        ]
        return "\n".join(parts)
