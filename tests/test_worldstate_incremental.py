"""Incremental world-state agent updates must match a full rebuild."""
import pytest

from emotionsim.core.config import Settings
from emotionsim.eval.harness import SCENARIO_REGISTRY
from emotionsim.models.run import Run
from emotionsim.models.scenario import Scenario
from emotionsim.simulation.engine import SimulationEngine


def _full_rebuild(engine) -> dict:
    """The pre-optimisation full-map rebuild, used as the reference."""
    agents_state = {}
    for agent_id, agent in engine.agents.items():
        location = engine._agent_locations.get(
            agent_id, agent.dynamic_state.get("location", "unknown")
        )
        agents_state[agent_id] = {
            "name": agent.name,
            "role": agent.role,
            "location": location,
            **agent.dynamic_state,
        }
    return agents_state


async def _run(db_session, steps: int = 8):
    db_session.add(Scenario(id="s", name="s", config={}, agent_templates=[]))
    db_session.add(Run(id="r" * 36, scenario_id="s", max_steps=steps))
    await db_session.commit()
    cfg = SCENARIO_REGISTRY["Rising Flood"]()
    engine = SimulationEngine("r" * 36, db_session, lambda t, d: None)
    engine._settings = Settings(_env_file=None)
    await engine.initialize({
        "seed": 7,
        "config": {**cfg["config"], "max_steps": steps},
        "agent_templates": cfg["agent_templates"],
    })
    return engine


@pytest.mark.asyncio
async def test_world_state_agents_match_full_rebuild_after_each_step(db_session):
    engine = await _run(db_session)
    for _ in range(8):
        await engine.step_once()
        assert engine.world_state["agents"] == _full_rebuild(engine)


@pytest.mark.asyncio
async def test_single_agent_update_matches_full_rebuild(db_session):
    engine = await _run(db_session)
    agent_id = next(iter(engine.agents))
    engine._update_agents_in_world_state()
    before = {k: dict(v) for k, v in engine.world_state["agents"].items()}

    engine.agents[agent_id].dynamic_state["stress_level"] = 9
    engine._update_agent_in_world_state(agent_id)

    expected = _full_rebuild(engine)
    assert engine.world_state["agents"] == expected
    # Other agents' entries are untouched (same objects).
    for aid, entry in engine.world_state["agents"].items():
        if aid != agent_id:
            assert entry == before[aid]


@pytest.mark.asyncio
async def test_removed_agent_drops_out_of_world_state(db_session):
    engine = await _run(db_session)
    agent_id = next(iter(engine.agents))
    engine._update_agents_in_world_state()
    engine.agents.pop(agent_id)
    engine._update_agent_in_world_state(agent_id)
    assert agent_id not in engine.world_state["agents"]
