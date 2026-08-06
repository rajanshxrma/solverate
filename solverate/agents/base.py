"""Provider-agnostic agent interface.

The harness (sandboxing, patch application, scoring) never imports a specific
model or vendor SDK. It only knows this interface. `MLXAgent` is the only
real implementation shipped here (a local model is what this project can
afford to actually run), but a future `OpenAIAgent` / `AnthropicAgent` /
`CodexAgent` that calls a real hosted API would plug in by implementing the
same `generate_patch` method and nothing else in the harness would change.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from solverate.task import Task


@dataclass
class AgentResponse:
    """What an agent hands back for one attempt at one task."""

    raw_output: str
    model_name: str
    latency_sec: float
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    metadata: dict = field(default_factory=dict)


class Agent(ABC):
    """Anything that can look at a task (and optional prior failure
    feedback) and produce raw text containing a proposed fix."""

    @abstractmethod
    def generate_patch(self, task: Task, feedback: Optional[str] = None) -> AgentResponse:
        """Produce a patch attempt for `task`.

        `feedback`, when given, is the real sandboxed test-failure output
        from a previous attempt on the same task; used by the retry /
        self-correction loop. Implementations that don't support
        self-correction may ignore it, but the real MLXAgent does not.
        """
        raise NotImplementedError

    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError
