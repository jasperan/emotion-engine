"""DatalakeWorker: the datalake must never block the simulation event loop."""
import asyncio
import threading
import time

import pytest

from emotionsim.datalake.worker import DatalakeWorker


class SlowLogger:
    """Stands in for DatalakeLogger whose Oracle writes hang."""

    def __init__(self, delay: float = 0.0, block: threading.Event | None = None):
        self.delay = delay
        self.block = block
        self.events: list[tuple[str, dict]] = []
        self.closed = False

    def on_event(self, event_type, data):
        if self.block is not None:
            self.block.wait(5)
        if self.delay:
            time.sleep(self.delay)
        self.events.append((event_type, data))

    def close(self):
        self.closed = True


async def test_submit_does_not_block_the_event_loop():
    release = threading.Event()
    created = SlowLogger(block=release)
    worker = DatalakeWorker(lambda: created)
    try:
        lag = 0.0

        async def ticker():
            nonlocal lag
            while True:
                start = time.perf_counter()
                await asyncio.sleep(0.01)
                lag = max(lag, time.perf_counter() - start - 0.01)

        task = asyncio.create_task(ticker())
        start = time.perf_counter()
        for i in range(5):
            worker.submit("step_completed", {"step": i, "world_state": {"i": i}})
        elapsed = time.perf_counter() - start
        await asyncio.sleep(0.05)
        task.cancel()

        assert elapsed < 0.05, f"submit blocked for {elapsed:.3f}s"
        assert lag < 0.05, f"event loop stalled for {lag:.3f}s"
    finally:
        release.set()
        worker.close()


def test_events_are_snapshotted_at_submit_time():
    logger = SlowLogger()
    worker = DatalakeWorker(lambda: logger)
    try:
        state = {"hazard": 1}
        worker.submit("step_completed", state)
        state["hazard"] = 9
    finally:
        worker.close()
    assert logger.events[-1][1] == {"hazard": 1}
    assert logger.closed


def test_backlog_is_bounded_when_the_database_is_down():
    release = threading.Event()
    logger = SlowLogger(block=release)
    worker = DatalakeWorker(lambda: logger, max_pending=10)
    try:
        for i in range(50):
            worker.submit("message", {"i": i})
        assert worker.dropped > 0
    finally:
        release.set()
        worker.close()
    assert len(logger.events) <= 50


def test_close_drains_queued_events_and_closes_logger():
    logger = SlowLogger()
    worker = DatalakeWorker(lambda: logger)
    for i in range(5):
        worker.submit("message", {"i": i})
    worker.close()
    assert [data["i"] for _, data in logger.events] == [0, 1, 2, 3, 4]
    assert logger.closed
