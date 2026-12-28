"""Pausing, restarting and controlling runs."""
from __future__ import annotations

import pytest

from emotionsim.core.config import get_settings
from emotionsim.models.run import Run, RunStatus
from emotionsim.models.scenario import Scenario
from emotionsim.simulation.engine import SimulationEngine
from emotionsim.simulation.manager import SimulationManager


async def _run(db, status: RunStatus = RunStatus.PENDING, max_steps: int = 3) -> Run:
    scenario = Scenario(name="S", description="", config={"max_steps": 50}, agent_templates=[])
    db.add(scenario)
    await db.flush()
    run = Run(scenario_id=scenario.id, status=status, max_steps=max_steps, seed=1)
    db.add(run)
    await db.commit()
    return run


@pytest.mark.asyncio
async def test_a_paused_run_is_stored_as_paused(db_session, monkeypatch):
    monkeypatch.setattr(get_settings(), "llm_backend", "stub")
    run = await _run(db_session)
    engine = SimulationEngine(run_id=run.id, db_session=db_session)
    engine.on_event = lambda kind, data: engine.__setattr__("_pause_requested", True) if kind == "step_completed" else None
    await engine.initialize({"config": {"max_steps": 3, "tick_delay": 0, "initial_state": {}}, "agent_templates": [], "seed": 1})
    await engine.start()
    await db_session.refresh(run)
    assert (run.status, engine.current_step) == (RunStatus.PAUSED, 1)


@pytest.mark.asyncio
async def test_a_restart_resumes_only_what_was_running(db_session, monkeypatch):
    runs = {status: await _run(db_session, status) for status in RunStatus}
    manager, resumed = SimulationManager(), []

    async def resume(db, run_id):
        resumed.append(run_id)

    monkeypatch.setattr(manager, "resume_run_from_db", resume)
    assert await manager.resume_all_active_runs(db_session) == 1
    assert resumed == [runs[RunStatus.RUNNING].id]


@pytest.mark.asyncio
async def test_a_run_stops_at_its_own_number_of_steps(db_session, monkeypatch):
    """The scenario says 50; whoever started the run said 2."""
    from emotionsim.core import database

    class Session:
        def __call__(self):
            return db_session

    monkeypatch.setattr(get_settings(), "llm_backend", "stub")
    monkeypatch.setattr(get_settings(), "datalake_enabled", False)
    monkeypatch.setattr(database, "async_session_maker", Session())
    run = await _run(db_session, max_steps=2)
    manager = SimulationManager()
    engine = await manager.start_run(db_session, run.id)
    assert engine.max_steps == 2
    await manager._tasks[run.id]
    assert engine.current_step == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["pause", "resume", "stop", "step"])
async def test_controlling_a_run_that_is_not_going_on_is_an_error(db_session, action):
    from fastapi import HTTPException

    from emotionsim.api.runs import control_run
    from emotionsim.auth.deps import TenantScope
    from emotionsim.schemas.run import RunControl

    run = await _run(db_session)
    with pytest.raises(HTTPException) as refused:
        await control_run(run.id, RunControl(action=action), db_session, TenantScope(None))
    assert refused.value.status_code == 409


@pytest.mark.asyncio
async def test_a_seeded_run_ignores_other_users_of_random(db_session, monkeypatch):
    """The server's other runs and sockets draw from the global generator all the time."""
    import random

    from emotionsim.eval.metrics import run_fingerprint
    from emotionsim.scenarios.rising_flood import get_rising_flood_config

    monkeypatch.setattr(get_settings(), "llm_backend", "stub")
    prints = []
    for noise in (0, 7):
        steps = []

        def on_event(kind, data, steps=steps, noise=noise):
            for _ in range(noise):
                random.random()
            if kind == "step_completed":
                steps.append(data)

        config = get_rising_flood_config()
        config["config"]["max_steps"] = 6
        engine = SimulationEngine(run_id=f"noise-{noise}", db_session=db_session, on_event=on_event)
        await engine.initialize({**config, "seed": 3})
        await engine.start()
        prints.append(run_fingerprint(steps))
    assert prints[0] == prints[1]
