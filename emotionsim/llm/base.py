"""LLM client base abstraction"""
import hashlib
from abc import ABC, abstractmethod
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Callable, Awaitable
from pydantic import BaseModel


# Sampling seed for the calls made inside the current agent turn. The engine sets it
# (see ``turn_seed``) when a seeded run asks for reproducible model output; clients read
# it through ``next_seed``. Unset means "let the server pick", the historical behaviour.
_turn_seed: ContextVar[list[int] | None] = ContextVar("llm_turn_seed", default=None)


@contextmanager
def turn_seed(*parts: Any):
    """Give every model call in this context its own seed, derived from *parts*."""
    digest = hashlib.sha256("\x1f".join(map(str, parts)).encode()).digest()
    token = _turn_seed.set([int.from_bytes(digest[:4], "big") >> 1])
    try:
        yield
    finally:
        _turn_seed.reset(token)


def next_seed() -> int | None:
    """Seed for the next model call, or None when the run is not seeded."""
    state = _turn_seed.get()
    if state is None:
        return None
    state[0] = (state[0] + 1) & 0x7FFFFFFF
    return state[0]


class LLMMessage(BaseModel):
    """Message format for LLM interactions"""
    role: str  # "system", "user", "assistant"
    content: str


class LLMResponse(BaseModel):
    """Structured response from LLM"""
    content: str
    raw_response: dict[str, Any] | None = None
    usage: dict[str, int] | None = None


class LLMClient(ABC):
    """Abstract base class for LLM clients"""

    @abstractmethod
    async def generate(
        self,
        messages: list[LLMMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        system: str | None = None,
        json_mode: bool = False,
        stream_callback: Callable[[str], Awaitable[None]] | None = None,
    ) -> LLMResponse:
        """
        Generate a response from the LLM.

        Args:
            messages: Conversation history
            model: Model identifier (uses default if None)
            temperature: Sampling temperature
            max_tokens: Maximum tokens in response
            system: System prompt (prepended to messages)
            json_mode: Whether to request JSON output

        Returns:
            LLMResponse with generated content
        """
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the LLM service is available"""
        pass
