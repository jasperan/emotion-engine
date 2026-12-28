"""Run-related Pydantic schemas"""
from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field

#: The largest whole number that JavaScript reads back exactly. Databases take a little more.
MAX_SEED = 2**53 - 1


class RunCreate(BaseModel):
    """Schema for creating a run"""
    scenario_id: str
    seed: int | None = Field(None, ge=-MAX_SEED, le=MAX_SEED)
    max_steps: int | None = Field(None, ge=1, le=10000)  # Override scenario default
    llm_backend: Literal["ollama", "vllm", "openai"] | None = None  # Override default provider
    # People know only what they can perceive, can help each other, and the seed
    # reaches the model. None = the server's GROUNDED_AGENTS_ENABLED.
    grounded: bool | None = None


class RunResponse(BaseModel):
    """Schema for run API responses"""
    id: str
    scenario_id: str
    status: str
    current_step: int
    max_steps: int
    seed: int | None
    grounded: bool
    # Known once the run has started; None for runs made before these were stored
    llm_backend: str | None
    model: str | None
    scenario_name: str | None
    world_state: dict[str, Any]
    metrics: dict[str, Any] = Field(validation_alias="public_metrics")
    evaluation: dict[str, Any]
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None

    class Config:
        from_attributes = True


class RunScenarioResponse(BaseModel):
    """The scenario a run was started with, which later edits do not change"""
    id: str
    name: str
    description: str
    config: dict[str, Any]
    agent_templates: list[dict[str, Any]]
    as_run: bool  # False: nothing was stored with this run, so this is the scenario as it is now


class RunControl(BaseModel):
    """Schema for run control commands"""
    action: Literal["start", "pause", "resume", "stop", "step"]


class StepResponse(BaseModel):
    """Schema for step API responses"""
    id: str
    run_id: str
    step_index: int
    state_snapshot: dict[str, Any]
    actions: list[dict[str, Any]]
    step_metrics: dict[str, Any]
    timestamp: datetime

    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    """Schema for message API responses"""
    id: str
    run_id: str
    from_agent_id: str | None
    to_target: str
    message_type: str
    content: str
    metadata: dict[str, Any] = Field(validation_alias='msg_metadata')
    step_index: int
    timestamp: datetime

    class Config:
        from_attributes = True


class WebSocketEvent(BaseModel):
    """Event sent over WebSocket"""
    event_type: Literal["step", "message", "agent_action", "state_change", "run_status", "error"]
    data: dict[str, Any]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
