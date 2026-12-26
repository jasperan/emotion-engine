"""Background writer for the datalake.

Oracle analytics writes are synchronous and can stall for tens of seconds when
the database is unreachable or wedged. ``DatalakeWorker`` runs a
``DatalakeLogger`` on a dedicated thread so the simulation event loop only
pays for an in-memory hand-off.

Events are deep-copied at submit time so the snapshot reflects the moment the
event was emitted (matching the synchronous path), and dropped once the
backlog exceeds ``max_pending``: analytics must never block or grow without
bound when the database is down.
"""

from __future__ import annotations

import copy
import logging
import queue
import threading
from typing import Any, Callable

logger = logging.getLogger(__name__)

_STOP = object()


class DatalakeWorker:
    """Owns a DatalakeLogger on a worker thread fed by a bounded backlog."""

    def __init__(
        self,
        factory: Callable[[], Any],
        *,
        max_pending: int = 10_000,
        close_timeout: float = 5.0,
    ) -> None:
        self._factory = factory
        self._max_pending = max_pending
        self._close_timeout = close_timeout
        self._queue: queue.Queue[Any] = queue.Queue()
        self._lock = threading.Lock()
        self._pending = 0
        self._closed = False
        self.dropped = 0
        self._thread = threading.Thread(
            target=self._run, name="datalake-writer", daemon=True
        )
        self._thread.start()

    def submit(self, event_type: str, data: dict[str, Any]) -> None:
        """Hand an event to the worker thread. Never blocks."""
        try:
            snapshot = copy.deepcopy(data)
        except Exception:
            snapshot = data
        with self._lock:
            if self._closed:
                return
            if self._pending >= self._max_pending:
                self.dropped += 1
                if self.dropped == 1 or self.dropped % 1000 == 0:
                    logger.warning(
                        "Datalake backlog full (%d events); dropped %d so far",
                        self._max_pending,
                        self.dropped,
                    )
                return
            self._pending += 1
        self._queue.put((event_type, snapshot))

    def _run(self) -> None:
        dl_logger = None
        while True:
            item = self._queue.get()
            if item is _STOP:
                break
            event_type, data = item
            try:
                if dl_logger is None:
                    dl_logger = self._factory()
                dl_logger.on_event(event_type, data)
            except Exception:
                logger.warning(
                    "Datalake worker failed on %s", event_type, exc_info=True
                )
            finally:
                with self._lock:
                    self._pending -= 1
        if dl_logger is not None:
            try:
                dl_logger.close()
            except Exception:
                logger.warning("Datalake close failed", exc_info=True)

    def close(self) -> None:
        """Drain queued events and close the logger, bounded by close_timeout."""
        with self._lock:
            if self._closed:
                return
            self._closed = True
        self._queue.put(_STOP)
        self._thread.join(self._close_timeout)
        if self._thread.is_alive():
            logger.warning(
                "Datalake worker did not finish draining within %.1fs",
                self._close_timeout,
            )
