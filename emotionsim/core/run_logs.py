"""Where a run writes its logs: one folder per run, so that runs never touch each other's files.

The engine opens the folder when a run starts. The choice travels in the execution context,
which asyncio tasks inherit, so runs that share a server keep apart. Logs are a convenience:
when the folder cannot be written, the run goes on without them.
"""
from __future__ import annotations

import logging
import os
import re
import sys
from contextvars import ContextVar
from pathlib import Path

logger = logging.getLogger(__name__)


class RunLog:
    """The log folder of one run; ``folder`` is None once writing to it failed."""

    def __init__(self, folder: Path | None) -> None:
        self.folder = folder


_current: ContextVar[RunLog | None] = ContextVar("run_log", default=None)
_warned: set[str] = set()


def user_state_dir() -> Path:
    """Where this user's programs keep state on this platform, for EmotionSim."""
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME") or "")
        if not base.is_absolute():  # unset, or relative, which the XDG specification says to ignore
            base = Path.home() / ".local" / "state"
    return base / "emotionsim"


def log_root() -> Path:
    """Folder that holds one folder per run (RUN_LOG_DIR, or the user's state directory)."""
    from emotionsim.core.config import get_settings

    configured = get_settings().run_log_dir
    return Path(configured).expanduser() if configured else user_state_dir() / "logs"


def open_run_log(run_id: str) -> None:
    """Send what this execution context logs from now on to the folder of *run_id*."""
    folder = None
    try:
        folder = log_root() / re.sub(r"[^A-Za-z0-9_-]", "_", run_id)
        folder.mkdir(parents=True, exist_ok=True)
    except (OSError, RuntimeError) as exc:  # RuntimeError: this user has no home directory
        _warn_once(folder, exc)
        folder = None
    _current.set(RunLog(folder))


def append(filename: str, line: str) -> None:
    """Add one line to a log of the current run. Does nothing outside a run."""
    log = _current.get()
    if log is None or log.folder is None:
        return
    try:
        with (log.folder / filename).open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError as exc:
        _warn_once(log.folder, exc)
        log.folder = None


def run_folders() -> set[Path]:
    """The log folders of all runs so far."""
    try:
        return {path for path in log_root().iterdir() if path.is_dir()}
    except OSError:
        return set()


def _warn_once(folder: Path | None, exc: Exception) -> None:
    where = str(folder.parent if folder else "the home directory")
    if where not in _warned:
        _warned.add(where)
        logger.warning("No run logs: cannot write to %s (%s). Set RUN_LOG_DIR to another folder.", where, exc)
