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
from collections import OrderedDict
from contextlib import suppress
from contextvars import ContextVar
from pathlib import Path
from typing import IO

logger = logging.getLogger(__name__)


class RunLog:
    """The log folder of one run; ``folder`` is None once writing to it failed.

    Files stay open between lines, because the token log gets one line per streamed token.
    They close when the run's tasks are gone and nothing refers to this object any more.
    """

    #: The least recently written file is closed when a run has more than this many.
    MAX_OPEN_FILES = 128

    def __init__(self, folder: Path | None) -> None:
        self.folder = folder
        self._files: OrderedDict[str, IO[str]] = OrderedDict()

    def write(self, filename: str, line: str) -> None:
        """Add a line and flush it, so that a viewer sees it at once."""
        fh = self._files.get(filename)
        if fh is None:
            if len(self._files) >= self.MAX_OPEN_FILES:
                self._files.popitem(last=False)[1].close()
            fh = self._files[filename] = (self.folder / filename).open("a", encoding="utf-8")
        self._files.move_to_end(filename)
        fh.write(line + "\n")
        fh.flush()

    def close(self) -> None:
        while self._files:
            with suppress(OSError):  # closing flushes, which fails on a full disk
                self._files.popitem()[1].close()

    __del__ = close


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
        log.write(filename, line)
    except OSError as exc:
        log.close()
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
