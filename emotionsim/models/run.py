"""Run database model"""
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any
from enum import Enum

from sqlalchemy import String, Integer, DateTime, ForeignKey, Enum as SQLEnum, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from emotionsim.core.config import get_settings
from emotionsim.core.database import Base, OracleJSON

if TYPE_CHECKING:
    from emotionsim.models.scenario import Scenario
    from emotionsim.models.agent import AgentModel
    from emotionsim.models.step import Step
    from emotionsim.models.message import Message
    from emotionsim.models.conversation import ConversationModel


#: Key in ``metrics`` for what the run was, as opposed to how it went. It lives there because
#: there is no migration tool, and a new column would break the databases people already have.
RECORD_KEY = "_record"


class RunStatus(str, Enum):
    """Run status enumeration"""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Run(Base):
    """A single simulation run of a scenario"""

    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )
    # Multi-tenant ownership: user id for authenticated creators, None = public
    tenant_id: Mapped[str | None] = mapped_column(String(36), nullable=True, default=None)
    scenario_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("scenarios.id"),
        nullable=False
    )

    # Run state
    status: Mapped[RunStatus] = mapped_column(
        SQLEnum(RunStatus),
        default=RunStatus.PENDING
    )
    current_step: Mapped[int] = mapped_column(Integer, default=0)
    max_steps: Mapped[int] = mapped_column(Integer, default=100)

    # Random seed for reproducibility
    seed: Mapped[int] = mapped_column(Integer, nullable=True)

    # World state JSON
    world_state: Mapped[dict] = mapped_column(OracleJSON, default=dict)

    # Metrics and evaluation results
    metrics: Mapped[dict] = mapped_column(OracleJSON, default=dict)
    evaluation: Mapped[dict] = mapped_column(OracleJSON, default=dict)

    # Knowledge graph reference
    graph_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc)
    )
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_runs_created_at", "created_at"),
        Index("ix_runs_scenario_id", "scenario_id"),
        Index("ix_runs_tenant_id", "tenant_id"),
    )

    @property
    def record(self) -> dict[str, Any]:
        """What the run was: ``grounded``, ``backend``, ``model``, ``requested_backend`` and the
        ``scenario`` as it was when the run started. Runs from earlier versions have no entries."""
        return (self.metrics or {}).get(RECORD_KEY, {})

    def remember(self, **facts: Any) -> None:
        """Add to the record. Values must not be edited afterwards."""
        self.metrics = {**(self.metrics or {}), RECORD_KEY: {**self.record, **facts}}

    @property
    def public_metrics(self) -> dict[str, Any]:
        """The metrics without the record."""
        return {k: v for k, v in (self.metrics or {}).items() if k != RECORD_KEY}

    def keep_metrics(self, metrics: dict[str, Any]) -> None:
        """Replace the metrics and leave the record alone."""
        self.metrics = {**metrics, RECORD_KEY: self.record} if self.record else metrics

    @property
    def grounded(self) -> bool:
        """Whether people know only what they can perceive.

        A run without a record follows the server's setting while it can still go on. For one that
        is over nobody knows, and it counts as not grounded, which was the default.
        """
        if "grounded" in self.record:
            return self.record["grounded"]
        over = self.status in (RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED)
        return not over and get_settings().grounded_agents_enabled is True

    @property
    def llm_backend(self) -> str | None:
        return self.record.get("backend")

    @property
    def model(self) -> str | None:
        return self.record.get("model")

    @property
    def scenario_name(self) -> str | None:
        """Name the scenario had when the run started."""
        return self.record.get("scenario", {}).get("name")

    # Relationships
    scenario: Mapped["Scenario"] = relationship(
        "Scenario",
        back_populates="runs"
    )
    agents: Mapped[list["AgentModel"]] = relationship(
        "AgentModel",
        back_populates="run",
        cascade="all, delete-orphan"
    )
    steps: Mapped[list["Step"]] = relationship(
        "Step",
        back_populates="run",
        cascade="all, delete-orphan"
    )
    messages: Mapped[list["Message"]] = relationship(
        "Message",
        back_populates="run",
        cascade="all, delete-orphan"
    )
    conversations: Mapped[list["ConversationModel"]] = relationship(
        "ConversationModel",
        back_populates="run",
        cascade="all, delete-orphan"
    )
