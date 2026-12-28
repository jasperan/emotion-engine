"""Agent-related Pydantic schemas"""
from typing import Any, Literal
from pydantic import BaseModel, Field

from emotionsim.schemas.persona import Persona



from emotionsim.schemas.item import Item

class AgentAction(BaseModel):
    """An action taken by an agent"""
    action_type: Literal[
        "move", "speak", "wait", "reflect", "help",
        "search", "take", "drop", "use", "interact",
        "explore",  # discover hidden locations
        "start_conversation", "join_conversation", "leave_conversation",
        "propose_task", "accept_task", "report_progress", "call_for_vote",
        "environment_update", "affect_agent",
        # Negotiation actions (Symphony-inspired state machine)
        "propose", "accept_proposal", "reject_proposal",
        "counter_propose", "withdraw_proposal",
        # Trust actions (bilateral trust signals)
        "share_plan", "vouch_for",
        # Leadership actions (emergent coordination)
        "coordinate", "delegate_task",
    ] = Field(..., description="Type of action")
    target: str | None = Field(None, description="Target of the action (agent, location, item)")
    parameters: dict[str, Any] = Field(default_factory=dict, description="Action-specific parameters")


class AgentMessage(BaseModel):
    """A message sent by an agent"""
    content: str = Field(..., description="Message content")
    to_target: str = Field(..., description="Target agent ID, room name, or 'broadcast'")
    message_type: Literal["direct", "room", "broadcast"] = Field("direct")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Optional metadata (e.g. context size)")


class AgentResponse(BaseModel):
    """Response from an agent's tick() method"""
    actions: list[AgentAction] = Field(default_factory=list, description="Actions to perform")
    message: AgentMessage | None = Field(None, description="Optional message to send")
    state_changes: dict[str, Any] = Field(default_factory=dict, description="Changes to agent's dynamic state")
    reasoning: str = Field("", description="Agent's internal reasoning (for logging)")


class AgentConfig(BaseModel):
    """Configuration for creating an agent"""
    model_config = {'protected_namespaces': ()}
    name: str
    role: Literal["environment", "human", "designer", "evaluator"]
    model_id: str = "phi3"
    provider: Literal["ollama", "anthropic"] = "ollama"
    environment_type: str | None = None  # What the environment agent simulates, e.g. "bushfire"
    persona: Persona | None = None  # Required for human agents
    background: bool = False  # Rule-based until promoted (hybrid populations)
    goals: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    initial_state: dict[str, Any] = Field(default_factory=dict)
    inventory: list[Item] = Field(default_factory=list, description="Initial inventory")


class AgentPlanStatus(BaseModel):
    """Current plan status for an agent"""
    goal: str
    current_step: str
    step_progress: str
    deadline_step: int | None = None


class AgentStatus(BaseModel):
    """Current status of an agent in a run"""
    id: str
    name: str
    role: str
    is_active: bool
    persona: Persona | None = None
    dynamic_state: dict[str, Any] = Field(default_factory=dict)
    inventory: list[Item] = Field(default_factory=list)
    current_plan: AgentPlanStatus | None = None
    last_reasoning: str | None = None
