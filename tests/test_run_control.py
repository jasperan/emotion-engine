"""Each control action works only in the statuses it makes sense in, also when requests overlap."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import emotionsim.models  # noqa: F401  (registers the tables)
from emotionsim.core import database
from emotionsim.core.config import get_settings
from emotionsim.main import app
from emotionsim.models.agent import AgentModel
from emotionsim.models.run import Run, RunStatus
from emotionsim.models.step import Step
from emotionsim.scenarios.library import scenario_row
from emotionsim.scenarios.rising_flood import create_rising_flood_scenario
from emotionsim.simulation.engine import SimulationEngine
from emotionsim.simulation.manager import SimulationManager


class Api:
    def __init__(self, client: httpx.AsyncClient, sessions, scenario_id: str):
        self.client, self.sessions, self.scenario_id = client, sessions, scenario_id

    async def new_run(self, steps: int = 3) -> str:
        made = await self.client.post("/api/runs/", json={"scenario_id": self.scenario_id, "seed": 1, "max_steps": steps})
        return made.json()["id"]

    async def control(self, run_id: str, action: str) -> int:
        return (await self.client.post(f"/api/runs/{run_id}/control", json={"action": action})).status_code

    async def finished(self, run_id: str) -> None:
        """Wait for whatever the server is doing with the run."""
        task = SimulationManager.get_instance()._tasks[run_id]
        await asyncio.wait({task}, timeout=60)
        assert task.done()

    async def stored(self, run_id: str) -> tuple[RunStatus, list[int], int]:
        async with self.sessions() as db:
            steps = (await db.execute(select(Step.step_index).where(Step.run_id == run_id).order_by(Step.step_index))).scalars()
            people = await db.scalar(select(func.count()).select_from(AgentModel).where(AgentModel.run_id == run_id))
            return (await db.get(Run, run_id)).status, list(steps), people


@pytest.fixture
async def api(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "llm_backend", "stub")
    monkeypatch.setattr(get_settings(), "datalake_enabled", False)
    monkeypatch.setattr(SimulationManager, "_instance", None)
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'runs.db'}")
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    monkeypatch.setattr(database, "async_session_maker", sessions)
    async with engine.begin() as conn:
        await conn.run_sync(database.Base.metadata.create_all)
    async with sessions() as db:
        scenario = scenario_row(create_rising_flood_scenario())
        db.add(scenario)
        await db.commit()
    app.middleware_stack = None  # a new rate limiter, so that other tests do not use this one's budget
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://localhost") as client:
        yield Api(client, sessions, scenario.id)
    await engine.dispose()


@pytest.fixture
def slow_steps(monkeypatch):
    """Steps set ``began`` and then wait for ``go_on``."""
    events, real = SimpleNamespace(began=asyncio.Event(), go_on=asyncio.Event()), SimulationEngine._execute_step

    async def step(self, *args):
        events.began.set()
        await events.go_on.wait()
        await real(self, *args)

    monkeypatch.setattr(SimulationEngine, "_execute_step", step)
    return events


@pytest.mark.asyncio
async def test_starting_a_run_twice_starts_it_once(api):
    run_id = await api.new_run()
    answers = await asyncio.gather(*(api.control(run_id, "start") for _ in range(3)))
    assert sorted(answers) == [200, 409, 409]
    await api.finished(run_id)
    people = len(create_rising_flood_scenario().agent_templates)
    assert await api.stored(run_id) == (RunStatus.COMPLETED, [1, 2, 3], people)


@pytest.mark.asyncio
async def test_a_finished_run_stays_as_it_is(api):
    run_id = await api.new_run()
    await api.control(run_id, "start")
    await api.finished(run_id)
    before = await api.stored(run_id)
    for action in ("start", "step", "stop", "pause", "resume"):
        assert await api.control(run_id, action) == 409, action
    assert await api.stored(run_id) == before


@pytest.mark.asyncio
async def test_pause_step_resume_and_stop(api, slow_steps):
    run_id = await api.new_run(steps=4)
    assert await api.control(run_id, "start") == 200
    assert await api.control(run_id, "resume") == await api.control(run_id, "step") == 409  # it is running
    await slow_steps.began.wait()  # a pause before the first step would leave none
    assert await api.control(run_id, "pause") == 200
    slow_steps.go_on.set()
    await api.finished(run_id)
    assert (await api.stored(run_id))[:2] == (RunStatus.PAUSED, [1])
    assert await api.control(run_id, "pause") == await api.control(run_id, "start") == 409

    assert sorted(await asyncio.gather(api.control(run_id, "step"), api.control(run_id, "step"))) == [200, 409]
    assert (await api.stored(run_id))[:2] == (RunStatus.PAUSED, [1, 2])

    slow_steps.go_on.clear()
    assert sorted(await asyncio.gather(api.control(run_id, "resume"), api.control(run_id, "resume"))) == [200, 409]
    assert await api.control(run_id, "stop") == 200
    assert await api.control(run_id, "stop") == await api.control(run_id, "resume") == 409
    assert (await api.stored(run_id))[:2] == (RunStatus.CANCELLED, [1, 2])


async def _paused(api, slow_steps, steps: int) -> str:
    """A run paused after its first step."""
    run_id = await api.new_run(steps)
    await api.control(run_id, "start")
    await slow_steps.began.wait()
    await api.control(run_id, "pause")
    slow_steps.go_on.set()
    await api.finished(run_id)
    return run_id


@pytest.mark.asyncio
async def test_a_run_can_be_stopped_during_a_single_step(api, slow_steps):
    run_id = await _paused(api, slow_steps, 3)
    slow_steps.go_on.clear()
    slow_steps.began.clear()
    step = asyncio.create_task(api.control(run_id, "step"))
    await slow_steps.began.wait()
    assert await api.control(run_id, "resume") == 409
    assert await api.control(run_id, "stop") == 200
    assert await step == 409
    assert (await api.stored(run_id))[:2] == (RunStatus.CANCELLED, [1])


@pytest.mark.asyncio
async def test_stopping_waits_for_the_statement_under_way(api, monkeypatch):
    """A commit cut off halfway can leave the database locked."""
    committing, go_on, real, cut_off = asyncio.Event(), asyncio.Event(), AsyncSession.commit, []

    async def commit(self):
        if asyncio.current_task() in SimulationManager.get_instance()._tasks.values():
            committing.set()
            try:
                await go_on.wait()
            except asyncio.CancelledError:
                cut_off.append(self)
                raise
        await real(self)

    monkeypatch.setattr(AsyncSession, "commit", commit)
    run_id = await api.new_run()
    await api.control(run_id, "start")
    await committing.wait()
    stop = asyncio.create_task(api.control(run_id, "stop"))
    await asyncio.wait({stop}, timeout=0.2)  # returns early only if stop does not wait
    go_on.set()
    assert (await stop, cut_off) == (200, [])
    assert (await api.stored(run_id))[0] == RunStatus.CANCELLED


@pytest.mark.asyncio
async def test_the_last_single_step_completes_the_run(api, slow_steps):
    run_id = await _paused(api, slow_steps, 2)
    assert await api.control(run_id, "step") == 200
    assert (await api.stored(run_id))[:2] == (RunStatus.COMPLETED, [1, 2])
    assert await api.control(run_id, "step") == 409


@pytest.mark.asyncio
@pytest.mark.parametrize("actions, status, steps", [
    (["step"], RunStatus.PAUSED, [1, 2]),
    (["step", "resume"], RunStatus.COMPLETED, [1, 2, 3]),
    (["resume"], RunStatus.COMPLETED, [1, 2, 3]),
    (["stop"], RunStatus.CANCELLED, [1]),
])
async def test_a_paused_run_can_go_on_after_a_restart(api, slow_steps, actions, status, steps):
    run_id = await _paused(api, slow_steps, 3)
    SimulationManager._instance = None
    for action in actions:
        assert await api.control(run_id, action) == 200
    if actions != ["stop"]:
        await api.finished(run_id)
    assert (await api.stored(run_id))[:2] == (status, steps)


@pytest.mark.asyncio
async def test_a_start_that_fails_can_be_repeated(api, monkeypatch):
    def no_model(_names):
        raise RuntimeError("no model")

    run_id = await api.new_run()
    with monkeypatch.context() as patch:
        patch.setattr("emotionsim.simulation.manager.backend_in_use", no_model)
        assert await api.control(run_id, "start") == 400
    assert await api.control(run_id, "start") == 200
    await api.finished(run_id)


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["seed", "max_steps"])
async def test_a_number_the_database_cannot_hold_is_refused(api, field):
    body = {"scenario_id": api.scenario_id, field: 10**30}
    assert (await api.client.post("/api/runs/", json=body)).status_code == 422
