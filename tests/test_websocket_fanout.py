"""WebSocket fan-out: one copy of each event per viewer, isolated slow viewers."""
import asyncio
import json

import pytest

from emotionsim.api.websocket import ConnectionManager, Viewer
from emotionsim.simulation import SimulationManager


class FakeSocket:
    """In-memory WebSocket; ``stalled`` models a client that stops reading."""

    def __init__(self, stalled: bool = False) -> None:
        self.frames: list[dict] = []
        self.stalled = stalled
        self.close_code: int | None = None

    async def accept(self) -> None:
        pass

    async def send_text(self, text: str) -> None:
        if self.stalled:
            await asyncio.Event().wait()
        self.frames.append(json.loads(text))

    async def close(self, code: int = 1000) -> None:
        self.close_code = code


@pytest.fixture
def manager(monkeypatch):
    instance = SimulationManager()
    monkeypatch.setattr(SimulationManager, "_instance", instance)
    return instance


async def _drain() -> None:
    for _ in range(20):
        await asyncio.sleep(0)


async def test_each_viewer_gets_each_event_once_and_in_order(manager):
    connections = ConnectionManager()
    sockets = [FakeSocket() for _ in range(5)]
    for socket in sockets:
        await connections.connect(socket, "run")

    for i in range(3):
        manager._dispatch_event("run", "message", {"i": i})
    await _drain()

    for socket in sockets:
        assert [f["event"] for f in socket.frames] == ["connected"] + ["message"] * 3
        assert [f["data"]["i"] for f in socket.frames[1:]] == [0, 1, 2]


async def test_viewers_leaving_do_not_end_the_stream_for_others(manager):
    connections = ConnectionManager()
    first, second = FakeSocket(), FakeSocket()
    first_viewer = await connections.connect(first, "run")
    second_viewer = await connections.connect(second, "run")

    connections.disconnect(first_viewer, "run")
    manager._dispatch_event("run", "message", {"i": 1})
    await _drain()
    assert [f["event"] for f in second.frames] == ["connected", "message"]

    connections.disconnect(second_viewer, "run")
    rejoined = FakeSocket()
    await connections.connect(rejoined, "run")
    manager._dispatch_event("run", "message", {"i": 2})
    await _drain()
    assert [f["data"].get("i") for f in rejoined.frames[1:]] == [2]


async def test_stalled_viewer_is_dropped_without_delaying_others(manager, monkeypatch):
    monkeypatch.setattr(Viewer, "MAX_PENDING_CHARS", 1000)
    connections = ConnectionManager()
    healthy, stalled = FakeSocket(), FakeSocket(stalled=True)
    await connections.connect(stalled, "run")
    await connections.connect(healthy, "run")

    for i in range(10):
        manager._dispatch_event("run", "message", {"i": i, "pad": "x" * 200})
        await _drain()

    assert [f["data"]["i"] for f in healthy.frames[1:]] == list(range(10))
    assert stalled.close_code == 1013
    assert healthy.close_code is None


async def test_events_are_captured_when_emitted(manager):
    connections = ConnectionManager()
    socket = FakeSocket()
    await connections.connect(socket, "run")

    state = {"hazard": 1}
    manager._dispatch_event("run", "step_completed", state)
    state["hazard"] = 9
    await _drain()

    assert socket.frames[-1]["data"] == {"hazard": 1}
