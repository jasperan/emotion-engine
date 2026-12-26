"""
Per-agent JSONL token logger.

Writes one JSONL file per agent under logs/agent_{sanitized_name}.jsonl,
tracking token-level events and aggregate statistics. Thread-safe via
asyncio locks for concurrent multi-agent logging.
"""

import asyncio
import json
import logging
import re
import time
from collections import OrderedDict
from pathlib import Path
from typing import IO, Optional

try:
    import resource
except ImportError:  # pragma: no cover - non-POSIX
    resource = None  # type: ignore[assignment]

logger = logging.getLogger(__name__)

BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
LOG_DIR = BACKEND_ROOT / "logs"

_instance: Optional["TokenLogger"] = None
_instance_lock = asyncio.Lock()


def _sanitize_name(name: str) -> str:
    """Convert an agent name to a safe filename component."""
    return re.sub(r"[^a-zA-Z0-9_-]", "_", name).strip("_").lower()


class TokenLogger:
    """Singleton JSONL token logger with per-agent files and statistics."""

    #: Open log files kept around; the least recently written is closed past this.
    MAX_OPEN_FILES = 1024

    def __init__(self) -> None:
        self._locks: dict[str, asyncio.Lock] = {}
        self._global_lock = asyncio.Lock()
        self._stats: dict[str, dict] = {}
        self._files: OrderedDict[Path, IO[str]] = OrderedDict()
        self._max_open_files = self.MAX_OPEN_FILES
        if resource is not None:
            soft, _ = resource.getrlimit(resource.RLIMIT_NOFILE)
            if soft > 0 and soft != resource.RLIM_INFINITY:
                # Leave headroom for sockets, DB connections and everything else.
                self._max_open_files = max(16, min(self.MAX_OPEN_FILES, soft - 64))
        self._log_dir = LOG_DIR
        self._init_log_dir()

    # ------------------------------------------------------------------
    # Initialisation helpers
    # ------------------------------------------------------------------

    def _init_log_dir(self) -> None:
        """Create the log directory and remove stale agent log files."""
        self._close_files()
        self._log_dir.mkdir(parents=True, exist_ok=True)
        for old_file in self._log_dir.glob("agent_*.jsonl"):
            try:
                old_file.unlink()
            except OSError:
                logger.warning("Failed to remove old log file: %s", old_file)

    def _close_files(self) -> None:
        """Close every cached file handle."""
        while self._files:
            _, fh = self._files.popitem(last=False)
            try:
                fh.close()
            except OSError:
                pass

    def _file_for(self, path: Path) -> IO[str]:
        """Return the cached append handle for *path*, opening it if needed.

        Handles stay open across tokens (one open per agent instead of one
        open+close per streamed token) and are flushed after every record so
        ``emotionsim.tui.admin_viewer`` tails them in real time. The cache is
        bounded so a run with many agents cannot exhaust file descriptors.
        """
        fh = self._files.get(path)
        if fh is not None:
            self._files.move_to_end(path)
            return fh
        if len(self._files) >= self._max_open_files:
            _, old = self._files.popitem(last=False)
            try:
                old.close()
            except OSError:
                pass
        fh = path.open("a", encoding="utf-8")
        self._files[path] = fh
        return fh

    def _log_path(self, agent_name: str) -> Path:
        return self._log_dir / f"agent_{_sanitize_name(agent_name)}.jsonl"

    async def _get_lock(self, agent_id: str) -> asyncio.Lock:
        async with self._global_lock:
            if agent_id not in self._locks:
                self._locks[agent_id] = asyncio.Lock()
            return self._locks[agent_id]

    # ------------------------------------------------------------------
    # Internal write
    # ------------------------------------------------------------------

    async def _write(self, agent_id: str, agent_name: str, record: dict) -> None:
        path = self._log_path(agent_name)
        lock = await self._get_lock(str(path))
        line = json.dumps(record, ensure_ascii=False) + "\n"
        async with lock:
            try:
                fh = self._file_for(path)
                fh.write(line)
                fh.flush()
            except OSError:
                # Drop a handle that went bad (directory removed, disk full).
                bad = self._files.pop(path, None)
                if bad is not None:
                    try:
                        bad.close()
                    except OSError:
                        pass
                logger.exception("Failed to write token log for agent %s", agent_name)

    # ------------------------------------------------------------------
    # Public logging methods
    # ------------------------------------------------------------------

    async def log_start(
        self, agent_id: str, agent_name: str, step: int
    ) -> None:
        await self._write(agent_id, agent_name, {
            "ts": time.time(),
            "event": "start",
            "agent": agent_name,
            "agent_id": agent_id,
            "step": step,
        })

    async def log_token(
        self, agent_id: str, agent_name: str, token: str
    ) -> None:
        await self._write(agent_id, agent_name, {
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
        await self._write(agent_id, agent_name, {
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
        await self._write(agent_id, agent_name, {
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

    def get_log_dir(self) -> Path:
        return self._log_dir

    def reset(self) -> None:
        """Clear all state and remove log files. Intended for testing."""
        self._stats.clear()
        self._locks.clear()
        self._init_log_dir()

    def close(self) -> None:
        """Close every open log file handle."""
        self._close_files()


async def get_token_logger() -> "TokenLogger":
    """Return the singleton TokenLogger, creating it on first call."""
    global _instance
    if _instance is None:
        async with _instance_lock:
            if _instance is None:
                _instance = TokenLogger()
    return _instance
