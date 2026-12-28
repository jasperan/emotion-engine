"""Run one scenario headlessly and return its recording."""
from __future__ import annotations

import copy
import time
import uuid
from collections.abc import Callable
from typing import Any

from emotionsim.lab.recording import Recorder


class RunFailed(RuntimeError):
    """The model did not answer, so there is nothing to look at."""


async def simulate(
    scenario: dict[str, Any],
    seed: int,
    steps: int,
    change: str | None = None,
    on_event: Callable[[str, dict[str, Any]], None] | None = None,
    disaster: dict[tuple[int, str], Any] | None = None,
) -> dict[str, Any]:
    """Grounded run of *scenario* in a throwaway in-memory database.

    Runs given the same *disaster* dict share it: the first one fills it, the others replay it.
    """
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

    from emotionsim.core.database import Base
    from emotionsim.core.runtime import detect_llm_backend
    from emotionsim.llm.router import LLMRouter
    from emotionsim.simulation.engine import SimulationEngine

    scenario = copy.deepcopy(scenario)  # the engine edits places in the config it is given
    backend = detect_llm_backend()
    client = LLMRouter.get_client()
    recorder = Recorder(
        copy.deepcopy(scenario), seed=seed, change=change, backend=backend,
        model="offline stub" if backend == "stub" else getattr(client, "default_model", backend),
    )

    def handle(kind: str, data: dict[str, Any]) -> None:
        if kind == "step_completed":
            recorder.add_step(data)
        if on_event is not None:
            on_event(kind, data)

    db_engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    try:
        async with db_engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)() as db:
            engine = SimulationEngine(run_id=str(uuid.uuid4()), db_session=db, on_event=handle)
            # Nobody reads the model-written evaluation of a lab run: skip its cost.
            engine.evaluate_on_completion = False
            engine.disaster = disaster
            await engine.initialize({
                "config": {**scenario["config"], "max_steps": steps},
                "agent_templates": scenario["agent_templates"],
                "seed": seed,
                "grounded": True,
                "description": scenario["description"],
            })
            started = time.monotonic()
            await engine.start()
            seconds = time.monotonic() - started
    finally:
        await db_engine.dispose()

    telemetry = engine.supervisor.get_all_telemetry().values()
    failed = sum(t["retry_count"] for t in telemetry)
    if failed and not any(t["tick_count"] for t in telemetry):
        reason = next((t["last_error"] for t in telemetry if t["last_error"]), "unknown error")
        raise RunFailed(f"The model never answered: {reason}")
    return recorder.finish(seconds=round(seconds, 1), failed_turns=failed)
