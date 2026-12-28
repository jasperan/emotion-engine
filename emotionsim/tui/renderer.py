"""Streaming output for ``--simple``: raw model text and events as they arrive."""

from typing import Any

from rich.console import Console
from rich.markup import escape

from emotionsim.tui.theme import PI_THEME
from emotionsim.tui.components import (
    step_border,
    event_panel,
    message_panel,
    world_state_panel,
    scene_border,
    scene_turn as render_scene_turn,
    scene_end,
)


class PiStyleLogger:
    """Prints tokens and events in the order they happen."""

    def __init__(self, console: Console | None = None):
        self.console = console or Console(theme=PI_THEME)
        self.last_stream_agent: str | None = None
        self._current_scene_location: str | None = None
        self._step_count: int = 0
        self._max_steps: int = 0

    def log_event(self, event_type: str, data: dict[str, Any]) -> None:
        """Log an event with pi styling."""
        # Flush streaming state
        if self.last_stream_agent:
            self.console.print()
            self.last_stream_agent = None

        if event_type == "step_completed":
            self._step_count = data.get("step", self._step_count)
            step_border(self.console, self._step_count, self._max_steps)

            # Show world state on first step and every 5 steps
            if self._step_count == 1 or self._step_count % 5 == 0:
                ws = data.get("world_state", {})
                if ws:
                    world_state_panel(self.console, ws)
            return

        # All other events
        event_panel(self.console, event_type, data)

    def log_message(self, message: dict[str, Any]) -> None:
        """Log a message with pi styling."""
        if self.last_stream_agent:
            self.console.print()
            self.last_stream_agent = None

        message_panel(self.console, message)

    def log_scene_boundary(self, location: str, participant_names: list[str]) -> None:
        """Print scene header separator."""
        scene_border(self.console, location, participant_names)

    def log_scene_turn(self, data: dict[str, Any]) -> None:
        """Render a cinematic scene turn."""
        location = data.get("location", "")
        if location and location != self._current_scene_location:
            participants = data.get("participants", [location])
            self.log_scene_boundary(location, participants)
            self._current_scene_location = location

        render_scene_turn(self.console, data)

    def log_scene_end(self) -> None:
        """Print scene footer."""
        scene_end(self.console)
        self._current_scene_location = None

    def log_token(self, agent_id: str, token: str, agent_name: str | None = None) -> None:
        """Log a streaming token."""
        if self.last_stream_agent != agent_id:
            if self.last_stream_agent is not None:
                self.console.print()

            name = agent_name or agent_id
            self.console.print(
                f"\n[pi.stream.agent]🤖 {escape(name)}:[/pi.stream.agent] ",
                end="",
            )
            self.last_stream_agent = agent_id

        self.console.print(token, end="")
