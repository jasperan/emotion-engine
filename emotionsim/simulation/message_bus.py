"""Message bus for agent-to-agent communication"""
import logging
from typing import Any, Callable
from datetime import datetime, timezone
from collections import defaultdict

from emotionsim.simulation.alias_registry import AliasRegistry

logger = logging.getLogger(__name__)


class MessageBus:
    """
    In-memory message bus for routing messages between agents.
    Supports direct, room, broadcast, and conversation-scoped message types.
    """

    def __init__(self):
        # Message queues per agent
        self._agent_queues: dict[str, list[dict[str, Any]]] = defaultdict(list)

        # Room subscriptions: room_name -> set of agent_ids
        self._room_subscriptions: dict[str, set[str]] = defaultdict(set)

        # All agents for broadcast
        self._all_agents: set[str] = set()

        # Message history for persistence
        self._message_history: list[dict[str, Any]] = []

        # Per-agent message history index: agent_id -> list of messages
        self._agent_message_history: dict[str, list[dict[str, Any]]] = defaultdict(list)

        # Per-room message history index: room_name -> list of messages
        self._room_message_history: dict[str, list[dict[str, Any]]] = defaultdict(list)

        # Conversation message history: conversation_id -> list of messages
        self._conversation_messages: dict[str, list[dict[str, Any]]] = defaultdict(list)

        # Agent names for display
        self._agent_names: dict[str, str] = {}

        # Alias registry for name resolution
        self.alias_registry = AliasRegistry()

        # Event callbacks
        self._on_message_callbacks: list[Callable[[dict[str, Any]], None]] = []

    def register_agent(self, agent_id: str, agent_name: str | None = None) -> None:
        """Register an agent with the message bus"""
        self._all_agents.add(agent_id)
        self._agent_queues[agent_id] = []
        if agent_name:
            self._agent_names[agent_id] = agent_name
            self.alias_registry.register(agent_id, agent_name)

    def restore_message(self, message: dict[str, Any]) -> None:
        """Re-insert a persisted message into history (used when resuming a run).

        Appends to the global history and, for conversation messages, to the
        matching conversation history index.
        """
        self._message_history.append(message)

        conv_id = (message.get("metadata") or {}).get("conversation_id")
        if conv_id:
            self._conversation_messages[conv_id].append(message)

    def unregister_agent(self, agent_id: str) -> None:
        """Unregister an agent from the message bus"""
        self._all_agents.discard(agent_id)
        self._agent_queues.pop(agent_id, None)
        self._agent_names.pop(agent_id, None)
        self.alias_registry.unregister(agent_id)
        # Remove from all rooms
        for room in self._room_subscriptions.values():
            room.discard(agent_id)

    def get_agent_name(self, agent_id: str) -> str:
        """Get the display name for an agent"""
        return self._agent_names.get(agent_id, agent_id)

    def join_room(self, agent_id: str, room_name: str) -> None:
        """Subscribe an agent to a room"""
        self._room_subscriptions[room_name].add(agent_id)

    def leave_room(self, agent_id: str, room_name: str) -> None:
        """Unsubscribe an agent from a room"""
        self._room_subscriptions[room_name].discard(agent_id)

    def send_direct(
        self,
        from_agent_id: str,
        to_agent_id: str,
        content: str,
        step_index: int,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Send a direct message to a specific agent"""
        message = {
            "id": f"msg_{len(self._message_history)}",
            "from_agent": from_agent_id,
            "from_agent_name": self.get_agent_name(from_agent_id),
            "to_target": to_agent_id,
            "to_agent_name": self.get_agent_name(to_agent_id),
            "message_type": "direct",
            "content": content,
            "step_index": step_index,
            "metadata": metadata or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        if to_agent_id in self._agent_queues:
            self._agent_queues[to_agent_id].append(message)

        self._message_history.append(message)
        self._agent_message_history[from_agent_id].append(message)
        self._notify_callbacks(message)

        return message

    def send_to_room(
        self,
        from_agent_id: str,
        room_name: str,
        content: str,
        step_index: int,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Send a message to all agents in a room"""
        message = {
            "id": f"msg_{len(self._message_history)}",
            "from_agent": from_agent_id,
            "from_agent_name": self.get_agent_name(from_agent_id),
            "to_target": room_name,
            "message_type": "room",
            "content": content,
            "step_index": step_index,
            "metadata": metadata or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        # Deliver to all room members except sender
        for agent_id in self._room_subscriptions.get(room_name, set()):
            if agent_id != from_agent_id:
                self._agent_queues[agent_id].append(message)

        self._message_history.append(message)
        self._agent_message_history[from_agent_id].append(message)
        self._room_message_history[room_name].append(message)
        self._notify_callbacks(message)

        return message

    def speak(
        self,
        from_agent_id: str,
        location: str,
        listener_ids: list[str],
        content: str,
        step_index: int,
    ) -> dict[str, Any]:
        """Say something aloud at *location*; only *listener_ids* hear it."""
        message = {
            "id": f"msg_{len(self._message_history)}",
            "from_agent": from_agent_id,
            "from_agent_name": self.get_agent_name(from_agent_id),
            "to_target": location,
            "message_type": "room",
            "location": location,
            "content": content,
            "step_index": step_index,
            "metadata": {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        for agent_id in listener_ids:
            self._agent_queues[agent_id].append(message)
        self._message_history.append(message)
        self._agent_message_history[from_agent_id].append(message)
        self._room_message_history[location].append(message)
        self._notify_callbacks(message)
        return message

    def send_to_conversation(
        self,
        from_agent_id: str,
        conversation_id: str,
        participant_ids: set[str],
        content: str,
        step_index: int,
        location: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Send a message to all participants in a conversation"""
        message = {
            "id": f"msg_{len(self._message_history)}",
            "from_agent": from_agent_id,
            "from_agent_name": self.get_agent_name(from_agent_id),
            "to_target": conversation_id,
            "message_type": "conversation",
            "conversation_id": conversation_id,
            "location": location,
            "content": content,
            "step_index": step_index,
            "metadata": metadata or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        # Deliver to all participants except sender
        for agent_id in participant_ids:
            if agent_id != from_agent_id:
                self._agent_queues[agent_id].append(message)

        # Store in conversation history
        self._conversation_messages[conversation_id].append(message)

        self._message_history.append(message)
        self._agent_message_history[from_agent_id].append(message)
        self._notify_callbacks(message)

        return message

    def broadcast(
        self,
        from_agent_id: str | None,
        content: str,
        step_index: int,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Broadcast a message to all agents"""
        message = {
            "id": f"msg_{len(self._message_history)}",
            "from_agent": from_agent_id,
            "from_agent_name": self.get_agent_name(from_agent_id) if from_agent_id else "System",
            "to_target": "broadcast",
            "message_type": "broadcast",
            "content": content,
            "step_index": step_index,
            "metadata": metadata or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        # Deliver to all agents except sender
        for agent_id in self._all_agents:
            if agent_id != from_agent_id:
                self._agent_queues[agent_id].append(message)

        self._message_history.append(message)
        if from_agent_id:
            self._agent_message_history[from_agent_id].append(message)
        self._notify_callbacks(message)

        return message

    def send_acp_message(self, acp_msg, step_index: int = 0):
        """Bridge method: convert ACPMessage to internal format and route."""
        content = acp_msg.payload.get("content", "")
        sender_name = acp_msg.sender.name

        from emotionsim.acp.message import ChannelType
        if acp_msg.channel == ChannelType.DIRECT and acp_msg.recipient:
            return self.send_direct(
                from_agent_id=sender_name,
                to_agent_id=acp_msg.recipient,
                content=content,
                step_index=step_index,
                metadata={"acp_msg_type": acp_msg.msg_type, "acp_id": acp_msg.id},
            )
        elif acp_msg.channel == ChannelType.BROADCAST:
            return self.broadcast(
                from_agent_id=sender_name,
                content=content,
                step_index=step_index,
                metadata={"acp_msg_type": acp_msg.msg_type, "acp_id": acp_msg.id},
            )
        elif (room_name := ChannelType.parse_room(acp_msg.channel)):
            return self.send_to_room(
                from_agent_id=sender_name,
                room_name=room_name,
                content=content,
                step_index=step_index,
                metadata={"acp_msg_type": acp_msg.msg_type, "acp_id": acp_msg.id},
            )
        return None

    def system_message(
        self,
        content: str,
        step_index: int,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Send a system message to all agents"""
        return self.broadcast(None, content, step_index, metadata)

    def get_messages(self, agent_id: str, clear: bool = True) -> list[dict[str, Any]]:
        """Get pending messages for an agent"""
        messages = self._agent_queues.get(agent_id, []).copy()
        if clear:
            self._agent_queues[agent_id] = []
        return messages

    def peek_messages(self, agent_id: str) -> list[dict[str, Any]]:
        """Peek at pending messages without clearing them"""
        return self._agent_queues.get(agent_id, []).copy()

    def get_conversation_messages(
        self,
        conversation_id: str,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Get message history for a specific conversation"""
        messages = self._conversation_messages.get(conversation_id, [])
        if limit:
            return messages[-limit:]
        return messages.copy()

    def get_history(
        self,
        run_id: str | None = None,
        from_agent_id: str | None = None,
        conversation_id: str | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Get message history with optional filters"""
        # Use per-agent index for O(1) lookup when filtering by agent
        if from_agent_id and not conversation_id:
            result = self._agent_message_history.get(from_agent_id, [])
        elif conversation_id and not from_agent_id:
            result = self._conversation_messages.get(conversation_id, [])
        elif from_agent_id and conversation_id:
            result = [
                m for m in self._agent_message_history.get(from_agent_id, [])
                if m.get("conversation_id") == conversation_id
            ]
        else:
            result = self._message_history

        if limit:
            result = result[-limit:]

        return result

    def get_messages_at_location(
        self,
        location: str,
        step_index: int | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        """Get messages at a specific location"""
        result = [
            m for m in self._message_history
            if m.get("location") == location
        ]

        if step_index is not None:
            result = [m for m in result if m.get("step_index") == step_index]

        if limit:
            result = result[-limit:]

        return result

    def clear(self) -> None:
        """Clear all messages and history"""
        self._agent_queues.clear()
        self._room_subscriptions.clear()
        self._all_agents.clear()
        self._message_history.clear()
        self._agent_message_history.clear()
        self._room_message_history.clear()
        self._conversation_messages.clear()
        self._agent_names.clear()

    def on_message(self, callback: Callable[[dict[str, Any]], None]) -> None:
        """Register a callback for new messages"""
        self._on_message_callbacks.append(callback)

    def _notify_callbacks(self, message: dict[str, Any]) -> None:
        """Notify all registered callbacks of a new message"""
        for callback in self._on_message_callbacks:
            try:
                callback(message)
            except Exception:
                logger.warning("Message bus callback error", exc_info=True)
