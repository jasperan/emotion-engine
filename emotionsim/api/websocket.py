"""WebSocket handler for real-time updates"""
import json
import asyncio
from datetime import datetime, timezone
from typing import Any, Callable
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect

from emotionsim.auth.deps import ensure_visible, resolve_scope
from emotionsim.core import database
from emotionsim.core.config import get_settings
from emotionsim.models.run import Run
from emotionsim.simulation import SimulationManager

router = APIRouter()

LOOPBACK = {"localhost", "127.0.0.1", "::1"}

EventHandler = Callable[[str, dict[str, Any]], None]


def _encode(event: str, data: Any = None) -> str:
    message: dict[str, Any] = {"event": event}
    if data is not None:
        message["data"] = data
    message["timestamp"] = datetime.now(timezone.utc).isoformat()
    return json.dumps(message, default=str)


class Viewer:
    """One WebSocket client: an outbox drained by a single writer task.

    The writer is the only thing that sends on the socket, so frames stay in
    order and a client that stops reading only ever delays itself.
    """

    #: Undelivered characters a client may fall behind by before it is dropped.
    MAX_PENDING_CHARS = 16_000_000

    def __init__(self, websocket: WebSocket) -> None:
        self.websocket = websocket
        self._outbox: asyncio.Queue[str] = asyncio.Queue()
        self._pending_chars = 0
        self._dropped = False
        self._close_task: asyncio.Task | None = None
        self._writer = asyncio.create_task(self._write())

    def send(self, frame: str) -> None:
        """Queue a frame. Never blocks; drops the client if it is too far behind."""
        if self._dropped:
            return
        if self._pending_chars and self._pending_chars + len(frame) > self.MAX_PENDING_CHARS:
            self._dropped = True
            self._writer.cancel()
            # 1013 = try again later: clients reconnect and get a fresh status.
            self._close_task = asyncio.create_task(self._close(1013))
            return
        self._pending_chars += len(frame)
        self._outbox.put_nowait(frame)

    async def _write(self) -> None:
        while True:
            frame = await self._outbox.get()
            try:
                await self.websocket.send_text(frame)
            except Exception:
                # Peer is gone; the endpoint's receive loop does the cleanup.
                self._dropped = True
                return
            self._pending_chars -= len(frame)

    async def _close(self, code: int) -> None:
        try:
            await self.websocket.close(code=code)
        except Exception:
            pass  # already closed by the peer

    def stop(self) -> None:
        self._dropped = True
        self._writer.cancel()


class ConnectionManager:
    """Fans run events out to WebSocket viewers.

    Holds one simulation subscription per run, however many viewers it has, so
    each event is serialized once and delivered once to each viewer.
    """

    def __init__(self) -> None:
        self._viewers: dict[str, list[Viewer]] = {}
        self._subscriptions: dict[str, tuple[SimulationManager, EventHandler]] = {}

    async def connect(self, websocket: WebSocket, run_id: str) -> Viewer:
        """Accept a WebSocket, send it the current status and start streaming."""
        await websocket.accept()

        # No await from here on: the status frame precedes every later event.
        manager = SimulationManager.get_instance()
        viewer = Viewer(websocket)
        viewer.send(_encode("connected", manager.get_run_status(run_id)))

        self._viewers.setdefault(run_id, []).append(viewer)
        if run_id not in self._subscriptions:
            def on_event(event_type: str, data: dict[str, Any]) -> None:
                self.broadcast(run_id, event_type, data)

            manager.subscribe(run_id, on_event)
            self._subscriptions[run_id] = (manager, on_event)
        return viewer

    def disconnect(self, viewer: Viewer, run_id: str) -> None:
        """Stop a viewer; the last one out ends the run's subscription."""
        viewer.stop()
        viewers = self._viewers[run_id]
        viewers.remove(viewer)
        if not viewers:
            del self._viewers[run_id]
            manager, on_event = self._subscriptions.pop(run_id)
            manager.unsubscribe(run_id, on_event)

    def broadcast(self, run_id: str, event_type: str, data: dict[str, Any]) -> None:
        """Queue an event for every viewer of a run."""
        frame = _encode(event_type, data)
        for viewer in self._viewers[run_id]:
            viewer.send(frame)


# Global connection manager
connection_manager = ConnectionManager()


def origin_allowed(origin: str | None, host: str) -> bool:
    """Whether a page from *origin* may open a WebSocket to a server addressed as *host*.

    CORS does not cover WebSockets, so any web page could otherwise listen in. Programs send
    no Origin. The port may differ: the dashboard is served from another one, and Vite's proxy
    puts 127.0.0.1 in the Host header of a page opened as localhost.
    """
    if origin is None:
        return True
    configured = {o.strip().rstrip("/") for o in get_settings().cors_origins.split(",")}
    if "*" in configured or origin in configured:
        return True
    try:
        page, server = urlsplit(origin).hostname, urlsplit(f"//{host}").hostname
    except ValueError:
        return False
    return page is not None and (page == server or {page, server} <= LOOPBACK)


@router.websocket("/ws/{run_id}")
async def websocket_endpoint(websocket: WebSocket, run_id: str):
    """WebSocket endpoint for run updates.

    Ownership is checked before the handshake is accepted. Private runs need
    the owner's API key, sent as an ``X-API-Key`` header or (for browsers,
    which cannot set headers on a WebSocket) an ``api_key`` query parameter.
    Public runs stay open to anonymous clients, but not to pages of other sites.
    """
    if not origin_allowed(websocket.headers.get("origin"), websocket.headers.get("host", "")):
        await websocket.close(code=1008)
        return
    api_key = websocket.headers.get("x-api-key") or websocket.query_params.get("api_key")
    try:
        # Short-lived session: the socket itself can stay open for hours.
        async with database.async_session_maker() as db:
            scope = await resolve_scope(api_key, db)
            ensure_visible(await db.get(Run, run_id), scope, "Run")
    except HTTPException:
        await websocket.close(code=1008)  # policy violation; rejected pre-accept
        return

    viewer = await connection_manager.connect(websocket, run_id)

    try:
        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Wait for client messages (commands)
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=30.0  # Ping every 30 seconds
                )

                # Parse and handle client commands
                try:
                    command = json.loads(data)
                    cmd_type = command.get("type")

                    if cmd_type == "ping":
                        viewer.send(_encode("pong"))
                    elif cmd_type == "get_status":
                        manager = SimulationManager.get_instance()
                        viewer.send(_encode("status", manager.get_run_status(run_id)))
                except json.JSONDecodeError:
                    pass

            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                viewer.send(_encode("ping"))

    except WebSocketDisconnect:
        pass
    finally:
        connection_manager.disconnect(viewer, run_id)
