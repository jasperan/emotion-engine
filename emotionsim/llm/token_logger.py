"""
Per-agent JSONL token logger.

Writes one JSONL file per agent, agent_{sanitized_name}.jsonl in the run's
log folder (see core/run_logs.py), tracking token-level events and aggregate
statistics.
"""

import asyncio
import json
import re
import time
from typing import Optional

from emotionsim.core.run_logs import append

_instance: Optional["TokenLogger"] = None
_instance_lock = asyncio.Lock()


def _sanitize_name(name: str) -> str:
    """Convert an agent name to a safe filename component."""
    return re.sub(r"[^a-zA-Z0-9_-]", "_", name).strip("_").lower()


class TokenLogger:
    """Singleton JSONL token logger with per-agent files and statistics."""

    def __init__(self) -> None:
        self._global_lock = asyncio.Lock()
        self._stats: dict[str, dict] = {}

    @staticmethod
    def _write(agent_name: str, record: dict) -> None:
        append(f"agent_{_sanitize_name(agent_name)}.jsonl", json.dumps(record, ensure_ascii=False))

    # ------------------------------------------------------------------
    # Public logging methods
    # ------------------------------------------------------------------

    async def log_start(
        self, agent_id: str, agent_name: str, step: int
    ) -> None:
        self._write(agent_name, {
            "ts": time.time(),
            "event": "start",
            "agent": agent_name,
            "agent_id": agent_id,
            "step": step,
        })

    async def log_token(
        self, agent_id: str, agent_name: str, token: str
    ) -> None:
        self._write(agent_name, {
            "ts": time.time(),
            "event": "token",
            "agent": agent_name,
            "t": token,
        })

    async def log_done(
        self,
        agent_id: str,
        agent_name: str,
        prompt_tokens: int,
        completion_tokens: int,
        latency_ms: float,
    ) -> None:
        self._write(agent_name, {
            "ts": time.time(),
            "event": "done",
            "agent": agent_name,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "latency_ms": latency_ms,
        })
        # Update aggregate stats
        async with self._global_lock:
            s = self._stats.setdefault(agent_id, {
                "agent_name": agent_name,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_latency_ms": 0.0,
                "call_count": 0,
            })
            s["prompt_tokens"] += prompt_tokens
            s["completion_tokens"] += completion_tokens
            s["total_latency_ms"] += latency_ms
            s["call_count"] += 1

    async def log_error(
        self, agent_id: str, agent_name: str, error: str
    ) -> None:
        self._write(agent_name, {
            "ts": time.time(),
            "event": "error",
            "agent": agent_name,
            "error": error,
        })

    # ------------------------------------------------------------------
    # Stats & utilities
    # ------------------------------------------------------------------

    def get_stats(self) -> dict:
        """Return a snapshot of per-agent aggregate statistics."""
        return {
            agent_id: {**s} for agent_id, s in self._stats.items()
        }


async def get_token_logger() -> "TokenLogger":
    """Return the singleton TokenLogger, creating it on first call."""
    global _instance
    if _instance is None:
        async with _instance_lock:
            if _instance is None:
                _instance = TokenLogger()
    return _instance
