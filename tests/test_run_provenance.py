"""A stored run says what it was: grounded or not, which model, and the scenario as it was then."""
from __future__ import annotations

import asyncio
import sys
import time

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from emotionsim.api import runs as api
from emotionsim.auth.deps import TenantScope
from emotionsim.core import database
from emotionsim.core.config import get_settings
from emotionsim.core.database import Base
from emotionsim.lab import page
from emotionsim.lab.recording import RecordingError, from_database
from emotionsim.models.run import RECORD_KEY, Run, RunStatus
from emotionsim.models.scenario import Scenario
from emotionsim.scenarios.bushfire import create_bushfire_scenario
from emotionsim.scenarios.library import scenario_row
from emotionsim.scenarios.rising_flood import create_rising_flood_scenario
from emotionsim.schemas.run import RunCreate, RunResponse
from emotionsim.simulation.manager import SimulationManager

ANYBODY = TenantScope(None)


@pytest.fixture
async def db(tmp_path, monkeypatch):
    """A database file, because every engine opens a session of its own."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/runs.db")
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    monkeypatch.setattr(database, "async_session_maker", sessions)
    monkeypatch.setattr(SimulationManager, "_instance", None)
    for name, value in (("llm_backend", "stub"), ("datalake_enabled", False), ("grounded_agents_enabled", False)):
        monkeypatch.setattr(get_settings(), name, value)
    async with sessions() as session:
        yield session
    await engine.dispose()


async def _flood(db) -> Scenario:
    scenario = scenario_row(create_rising_flood_scenario())
    db.add(scenario)
    await db.commit()
    return scenario


async def _run(db, scenario: Scenario, **options) -> Run:
    """Create, start and finish a run the way the API does."""
    run = await api.create_run(RunCreate(scenario_id=scenario.id, seed=1, max_steps=1, **options), db, ANYBODY)
    manager = SimulationManager.get_instance()
    await manager.start_run(db, run.id)
    await manager._tasks[run.id]
    await db.refresh(run)
    return run


@pytest.mark.asyncio
@pytest.mark.parametrize("server,asked,effective", [
    (False, None, False), (True, None, True), (False, True, True), (True, False, False),
])
async def test_grounded_is_the_runs_own_choice_or_else_the_servers(db, monkeypatch, server, asked, effective):
    monkeypatch.setattr(get_settings(), "grounded_agents_enabled", server)
    run = await _run(db, await _flood(db), grounded=asked)
    engine = SimulationManager.get_instance().get_engine(run.id)
    assert engine.grounded is effective
    assert {agent.grounded for agent in engine.agents.values()} == {effective}
    assert RunResponse.model_validate(run).grounded is effective


@pytest.mark.asyncio
async def test_a_restart_with_other_settings_keeps_a_run_grounded(db, monkeypatch):
    run = await _run(db, await _flood(db), grounded=True)
    run.status, run.max_steps = RunStatus.PAUSED, 2
    await db.commit()
    restarted = SimulationManager()
    engine = await restarted.resume_run_from_db(db, run.id)
    assert engine.grounded and all(agent.grounded for agent in engine.agents.values())
    await restarted._tasks[run.id]
    await db.refresh(run)
    assert (run.status, run.current_step, run.grounded) == (RunStatus.COMPLETED, 2, True)
    assert run.model == "offline stub"


@pytest.mark.asyncio
async def test_a_resumed_run_names_both_models(db, monkeypatch):
    run = await _run(db, await _flood(db))
    run.remember(backend="ollama", model="qwen3.5:4b")
    run.status = RunStatus.PAUSED
    await db.commit()
    restarted = SimulationManager()
    await restarted.resume_run_from_db(db, run.id)
    await restarted._tasks[run.id]
    await db.refresh(run)
    assert run.model == "qwen3.5:4b, then offline stub"


@pytest.mark.asyncio
async def test_a_resumed_bushfire_does_not_turn_into_a_flood(db):
    scenario = scenario_row(create_bushfire_scenario())
    db.add(scenario)
    await db.commit()
    run = await _run(db, scenario)

    def environment(manager):
        return next(a for a in manager.get_engine(run.id).agents.values() if a.role == "environment")

    before = environment(SimulationManager.get_instance())
    scenario.config = {**scenario.config, "dynamics": {"intensity_growth": 9}}  # edited meanwhile
    run.status = RunStatus.PAUSED
    await db.commit()
    restarted = SimulationManager()
    await restarted.resume_run_from_db(db, run.id)
    after = environment(restarted)
    await restarted._tasks[run.id]
    assert (after.environment_type, after.dynamics_config) == (before.environment_type, before.dynamics_config)
    assert after.environment_type == "bushfire" and "fire_spread_rate" in after.dynamics_config


@pytest.mark.asyncio
@pytest.mark.parametrize("installed,answers", [
    (["gemma3:4b", "qwen3.5:4b"], "gemma3:4b"),  # the built-in scenarios ask for gemma3
    (["qwen3.5:4b"], "qwen3.5:4b"),
])
async def test_the_named_model_is_the_one_that_answers(monkeypatch, installed, answers):
    from emotionsim import cli
    from emotionsim.core import runtime
    from emotionsim.lab import cast, runner
    from emotionsim.llm import ollama
    from emotionsim.llm.base import LLMResponse
    from emotionsim.llm.router import LLMRouter

    class Server:
        """Stands in for httpx.Client: an Ollama that has the *installed* models."""
        status_code = 200

        def __init__(self, **_): ...
        def __enter__(self): return self
        def __exit__(self, *_): ...
        def get(self, url): return self
        def json(self): return {"models": [{"name": tag} for tag in installed]}

    asked = set()

    async def generate(self, messages, model=None, **_):
        asked.add(ollama.resolve_ollama_tag(self.native_url, model, default=self.default_model))
        return LLMResponse(content="{}")

    monkeypatch.setattr("httpx.Client", Server)
    monkeypatch.setattr(ollama.OllamaClient, "generate", generate)
    monkeypatch.setattr(LLMRouter, "_clients", {})
    for name, value in (("llm_backend", "ollama"), ("ollama_default_model", "qwen3.5:4b")):
        monkeypatch.setattr(get_settings(), name, value)
    runtime.reset_detection()
    ollama.clear_tag_cache()
    try:
        flood = cast.builtin_scenario("Rising Flood")
        with cli.console.capture() as printed:
            chosen = await cli.choose_model(flood["agent_templates"])
        recording = await runner.simulate(flood, seed=1, steps=1)
    finally:
        runtime.reset_detection()
        ollama.clear_tag_cache()
    assert asked == {answers}
    assert chosen["model"] == recording["run"]["model"] == answers
    assert f"Model: {answers} (ollama)" in printed.get()


@pytest.mark.asyncio
async def test_editing_the_scenario_does_not_change_a_past_run(db):
    scenario = await _flood(db)
    run = await _run(db, scenario)
    before = await from_database(db, run.id)

    scenario.name = "Edited"
    scenario.agent_templates = scenario.agent_templates[:3]
    await db.commit()

    after = await from_database(db, run.id)
    assert after == before
    assert (len(after["people"]), after["run"]["scenario"]) == (10, "Rising Flood")
    shown = await api.get_run_scenario(run.id, db, ANYBODY)
    assert (shown["as_run"], shown["name"], len(shown["agent_templates"])) == (True, "Rising Flood", 11)
    assert RunResponse.model_validate(run).scenario_name == "Rising Flood"


@pytest.mark.asyncio
async def test_a_stored_stub_run_still_says_that_no_model_was_used(db):
    run = await _run(db, await _flood(db))
    recording = await from_database(db, run.id)
    assert (recording["run"]["backend"], recording["run"]["model"], recording["run"]["grounded"]) == ("stub", "offline stub", False)
    assert '"backend": "stub"' in page.render(recording)
    response = RunResponse.model_validate(run)
    assert (response.llm_backend, response.model) == ("stub", "offline stub")
    # The record shares a column with the metrics; readers of the metrics must not see it.
    assert response.metrics["avg_health"] > 0
    assert RECORD_KEY in run.metrics and RECORD_KEY not in response.metrics
    assert (await api.get_run_metrics(run.id, db, ANYBODY))["metrics"] == response.metrics


@pytest.mark.asyncio
async def test_runs_of_earlier_versions_still_work(db):
    scenario = await _flood(db)
    run = await _run(db, scenario)
    run.metrics = run.public_metrics
    await db.commit()
    recording = await from_database(db, run.id)
    assert len(recording["people"]) == 10 and "backend" not in recording["run"]
    assert (await api.get_run_scenario(run.id, db, ANYBODY))["as_run"] is False
    response = RunResponse.model_validate(run)
    assert (response.grounded, response.model, response.scenario_name) == (False, None, None)


@pytest.mark.asyncio
@pytest.mark.parametrize("query", ["", "%", "_", "a%"])
async def test_wildcards_do_not_open_an_arbitrary_run(db, query):
    await _run(db, await _flood(db))
    assert await from_database(db, query) is None


@pytest.mark.asyncio
async def test_an_id_that_fits_two_runs_is_refused(db):
    scenario = await _flood(db)
    db.add_all(Run(id=id_, scenario_id=scenario.id) for id_ in ("abc-1", "abc-2"))
    await db.commit()
    with pytest.raises(RecordingError, match="Several runs"):
        await from_database(db, "abc")


def test_a_run_needs_at_least_one_step(db_client):
    for steps in (0, -5):
        assert db_client.post("/api/runs/", json={"scenario_id": "x", "max_steps": steps}).status_code == 422
    assert db_client.post("/api/runs/", json={"scenario_id": "x", "max_steps": 1}).status_code == 404


@pytest.fixture
def db_client(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from emotionsim.main import app

    monkeypatch.setattr(get_settings(), "sqlite_db_path", str(tmp_path / "api.db"))
    with TestClient(app) as client:
        yield client


@pytest.mark.asyncio
async def test_several_programs_can_create_the_same_new_database(tmp_path):
    """All at the same moment: without a lock, all but one find the tables half made."""
    code = (
        "import asyncio, sys, time; import emotionsim.models; from emotionsim.core import database as d;"
        "d.configure_engine('sqlite+aiosqlite:///' + sys.argv[1]);"
        "time.sleep(max(0, float(sys.argv[2]) - time.time())); asyncio.run(d.init_db())"
    )
    at = str(time.time() + 3)
    started = [
        await asyncio.create_subprocess_exec(
            sys.executable, "-c", code, str(tmp_path / "new.db"), at, stderr=asyncio.subprocess.PIPE,
        ) for _ in range(6)
    ]
    for process in started:
        _, error = await process.communicate()
        assert process.returncode == 0, error.decode()[-600:]


@pytest.mark.asyncio
async def test_the_environment_of_a_server_run_is_told_the_scenario(db):
    """The command line passed the description on, the server did not: same seed, another run."""
    scenario = await _flood(db)
    run = await _run(db, scenario, grounded=True)
    engine = SimulationManager.get_instance().get_engine(run.id)
    environment = next(a for a in engine.agents.values() if a.role == "environment")
    assert scenario.description and scenario.description in environment.build_context(engine.world_state, [])
