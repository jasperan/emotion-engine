"""Grounded people (GROUNDED_AGENTS_ENABLED): perception, help, one move per step, seeds."""
from __future__ import annotations

import json

import pytest

from emotionsim.agents.environment import EnvironmentAgent
from emotionsim.agents.grounded import character, spoken_words
from emotionsim.core.config import Settings, get_settings
from emotionsim.llm import base as llm_base
from emotionsim.llm.base import LLMResponse
from emotionsim.llm.router import LLMRouter
from emotionsim.schemas.agent import AgentAction, AgentMessage, AgentResponse
from emotionsim.simulation.engine import SimulationEngine


def _person(name: str, location: str, **extra) -> dict:
    persona = {
        "name": name, "age": 40, "sex": "female", "occupation": "Baker", "location": location,
        "stress_level": 5, "health": 10, **extra,
    }
    return {"name": name, "role": "human", "persona": persona, "goals": ["Survive"]}


PLACES = {
    "bridge": {"description": "An old bridge. Victor is here, frozen.", "nearby": ["street"],
               "observations": ["It creaks", "Someone needs to help Victor cross"], "hazard_affected": True},
    "street": {"description": "A flooded street.", "nearby": ["bridge", "safe_hill"], "hazard_affected": True},
    "safe_hill": {"description": "High ground.", "nearby": ["street"], "hazard_affected": False},
}


class ScriptedClient:
    """Answers act prompts from a script keyed by first name; records everything it was asked."""

    default_model = "scripted"

    def __init__(self, script: dict[str, list[dict]]):
        self.script = {k: list(v) for k, v in script.items()}
        self.acts: list[tuple[str, str]] = []
        self.seeds: list[int | None] = []
        self.prompts: list[str] = []

    async def generate(self, messages, model=None, temperature=0.7, max_tokens=0, system=None,
                       json_mode=False, stream_callback=None):
        self.seeds.append(llm_base.next_seed())
        text = (system or "") + "\n".join(m.content for m in messages)
        self.prompts.append(text)
        if "analyzing a situation" in text:
            answer = {"urgency": "high", "assessment": "Water.", "top_need": "safety"}
        elif "creating an action plan" in text:
            answer = {"goal": "Get out", "steps": ["Go"], "success_criteria": "Dry", "fallback": None}
        elif system and system.startswith("You are "):
            name = system.removeprefix("You are ").split()[0]
            self.acts.append((name, messages[-1].content))
            queue = self.script.get(name) or [{}]
            answer = {"action": f"{name} waits.", "speech": None, "thought": "", "emotion": "calm",
                      "helps": None, "move_to": None, "stress_level": 5, **queue.pop(0)}
        else:
            answer = {}
        return LLMResponse(content=json.dumps(answer), usage={})


@pytest.fixture
def grounded(monkeypatch, db_session):
    monkeypatch.setattr(get_settings(), "grounded_agents_enabled", True)
    # In the order they are written, so that a script knows who goes first.
    monkeypatch.setattr(SimulationEngine, "place_in_line", lambda self, agent_id: list(self.agents).index(agent_id))

    async def run(script, people, steps=1, seed=7, places=PLACES):
        client = ScriptedClient(script)
        monkeypatch.setattr(LLMRouter, "get_client", staticmethod(lambda provider=None: client))
        engine = SimulationEngine(run_id=f"grounded-{seed}-{steps}", db_session=db_session)
        engine.evaluate_on_completion = False
        await engine.initialize({
            "config": {"max_steps": steps, "initial_state": {"hazard_level": 5, "locations": json.loads(json.dumps(places))}},
            "agent_templates": people, "seed": seed,
        })
        await engine.start()
        where = {a.name: engine._agent_locations[a.id] for a in engine.agents.values()}
        return engine, client, where

    return run


@pytest.mark.asyncio
async def test_prompt_holds_only_what_the_person_can_perceive(grounded):
    _, client, _ = await grounded({}, [_person("Ada Lovelace", "bridge"), _person("Bo Ek", "street"),
                                       _person("Cy Young", "safe_hill")])
    ada = next(prompt for name, prompt in client.acts if name == "Ada")
    assert "Bo Ek" in ada  # next door: visible
    assert "Cy Young" not in ada  # two places away: not visible
    assert "It creaks" in ada
    everything = "\n".join(client.prompts)
    assert "hazard_affected" not in everything and "agent_trust" not in everything  # no raw state


@pytest.mark.asyncio
async def test_static_descriptions_do_not_place_people_who_may_have_left(grounded):
    _, client, _ = await grounded({}, [_person("Ada Lovelace", "bridge"), _person("Victor Kozlov", "safe_hill")])
    ada = next(prompt for name, prompt in client.acts if name == "Ada")
    assert "Victor" not in ada
    assert "An old bridge." in ada


@pytest.mark.asyncio
async def test_speech_reaches_the_next_place_and_no_further(grounded):
    say = [{"speech": "Over here!"}]
    _, client, _ = await grounded({"Ada": say}, [_person("Ada Lovelace", "bridge"), _person("Bo Ek", "street"),
                                                 _person("Cy Young", "safe_hill")], steps=2)
    heard = {name for name, prompt in client.acts if 'shouting from the bridge): "Over here!"' in prompt}
    assert heard == {"Bo"}


@pytest.mark.asyncio
async def test_helping_and_moving_brings_the_other_person_along(grounded):
    engine, _, where = await grounded(
        {"Ada": [{"helps": "victor", "move_to": "the street", "action": "Ada pulls him up."}],
         "Victor": [{"move_to": "street"}]},
        [_person("Ada Lovelace", "bridge", extraversion=9), _person("Victor Kozlov", "bridge")],
    )
    assert where == {"Ada Lovelace": "street", "Victor Kozlov": "street"}
    victor = next(a for a in engine.agents.values() if a.name == "Victor Kozlov")
    ada = next(a for a in engine.agents.values() if a.name == "Ada Lovelace")
    assert victor.agent_memory.get_relationship(ada.id).trust_level == 6


@pytest.mark.asyncio
async def test_nobody_moves_twice_in_one_step(grounded):
    _, _, where = await grounded(
        {"Ada": [{"helps": "Victor Kozlov", "move_to": "street"}], "Victor": [{"move_to": "safe_hill"}]},
        [_person("Ada Lovelace", "bridge", extraversion=9), _person("Victor Kozlov", "bridge")],
    )
    assert where["Victor Kozlov"] == "street"


@pytest.mark.asyncio
async def test_helping_somebody_elsewhere_fails_and_the_person_is_told(grounded):
    _, client, where = await grounded(
        {"Ada": [{"helps": "Bo Ek"}]},
        [_person("Ada Lovelace", "bridge"), _person("Bo Ek", "street")], steps=2,
    )
    second = [prompt for name, prompt in client.acts if name == "Ada"][1]
    assert "You could not help Bo Ek: they are not here." in second


@pytest.mark.asyncio
async def test_everybody_in_a_crowded_place_gets_a_turn(grounded):
    names = ["Ada A", "Bo B", "Cy C", "Di D", "Ed E"]  # more people than turns per scene (3)
    _, client, _ = await grounded({}, [_person(n, "safe_hill") for n in names], steps=2)
    assert {name for name, _ in client.acts} == {"Ada", "Bo", "Cy", "Di", "Ed"}


@pytest.mark.asyncio
async def test_the_run_seed_decides_the_model_seeds(grounded):
    people = [_person("Ada Lovelace", "bridge"), _person("Bo Ek", "street")]
    _, first, _ = await grounded({}, people, seed=7)
    _, again, _ = await grounded({}, people, seed=7, steps=1)
    _, other, _ = await grounded({}, people, seed=8)
    assert None not in first.seeds and len(set(first.seeds)) == len(first.seeds)
    assert sorted(first.seeds) == sorted(again.seeds)
    assert set(first.seeds).isdisjoint(other.seeds)


def test_default_mode_sends_no_seed():
    assert Settings(_env_file=None).grounded_agents_enabled is False
    assert llm_base.next_seed() is None


@pytest.mark.asyncio
async def test_a_dead_person_lowers_the_average_health(db_session):
    engine = SimulationEngine(run_id="metrics", db_session=db_session)
    await engine.initialize({"config": {"max_steps": 1, "initial_state": {"locations": PLACES}},
                             "agent_templates": [_person("Ada A", "bridge"), _person("Bo B", "bridge")]})
    next(iter(engine.agents.values())).dynamic_state["health"] = 0
    assert engine._compute_step_metrics()["avg_health"] == 5.0


@pytest.mark.asyncio
async def test_an_unknown_place_from_the_environment_does_not_join_the_map(db_session):
    engine = SimulationEngine(run_id="map", db_session=db_session)
    engine.world_state["locations"] = {"safe_hill": {"nearby": []}}
    engine._apply_environment_update({"affected_locations": ["Safe Hill", "the old harbour"]})
    assert engine.world_state["locations"] == {"safe_hill": {"nearby": [], "hazard_affected": True}}


@pytest.mark.parametrize("written,words", [
    ('Ada shouts, "Run now!"', "Run now!"),
    ("Mei-Lin says, 'I am scared but you are here.'", "I am scared but you are here."),
    ('Shout: "Stay here!"', "Stay here!"),
    ("They say the hill is safe.", "They say the hill is safe."),
    ('He said "no" and I believe him.', 'He said "no" and I believe him.'),
])
def test_only_the_spoken_words_are_kept(written, words):
    assert spoken_words(written) == words


@pytest.mark.asyncio
async def test_two_runs_can_share_one_disaster(grounded, monkeypatch):
    """The second run gets the first one's hazard, places in danger and narration, without a model call."""
    asked = []

    async def tick(self, *args, **kwargs):
        asked.append(self.name)
        return AgentResponse(
            actions=[AgentAction(action_type="environment_update", parameters={"hazard_level": 6, "affected_locations": ["safe_hill"]})],
            message=AgentMessage(content="The hill floods.", to_target="broadcast"),
        )

    monkeypatch.setattr(EnvironmentAgent, "tick", tick)
    disaster = {}
    init = SimulationEngine.__init__

    def with_disaster(self, *args, **kwargs):
        init(self, *args, **kwargs)
        self.disaster = disaster

    monkeypatch.setattr(SimulationEngine, "__init__", with_disaster)
    environment = {"role": "environment", "name": "Water", "environment_type": "flood"}
    first, _, _ = await grounded({}, [environment, _person("Ada Lovelace", "bridge")])
    second, client, _ = await grounded({}, [environment, _person("Bo Ek", "bridge")], seed=8)
    assert asked == ["Water"]
    assert first.world_state["hazard_level"] == second.world_state["hazard_level"] == 6
    assert second.world_state["locations"]["safe_hill"]["hazard_affected"]
    assert "The hill floods." in client.acts[0][1]


@pytest.mark.asyncio
async def test_the_environment_is_told_the_scenario_but_not_who_is_where(grounded):
    environment = {"role": "environment", "name": "Water"}
    engine, _, _ = await grounded({}, [environment, _person("Ada Lovelace", "bridge")])
    agent = next(a for a in engine.agents.values() if a.role == "environment")
    agent.situation = "A lift is stuck."
    told = agent.get_system_prompt() + agent.build_context(engine.world_state, [{"from_agent_name": "Ada Lovelace", "content": "Help!"}])
    assert "A lift is stuck." in told and "flood disaster" not in told
    assert "Ada" not in told and "Help!" not in told


@pytest.mark.asyncio
async def test_somebody_who_was_led_is_told_they_cannot_go_on(grounded):
    script = {"Ada": [{"move_to": "street", "helps": "Bo Ek"}], "Bo": [{"move_to": "safe_hill"}]}
    _, client, where = await grounded(script, [_person("Ada Lovelace", "bridge"), _person("Bo Ek", "bridge")])
    assert where["Bo Ek"] == "street"
    assert "you cannot go anywhere else until the next one" in client.acts[1][1]


@pytest.mark.asyncio
async def test_goals_and_every_trait_reach_the_prompt(grounded):
    person = _person("Ada Lovelace", "bridge", risk_tolerance=9)
    person["goals"] = ["Find the lifeboat"]
    engine, _, _ = await grounded({}, [person, _person("Bo Ek", "street")])
    ada = next(a for a in engine.agents.values() if a.name == "Ada Lovelace")
    text = character(ada.persona, ada.goals)
    assert "Find the lifeboat" in text and "You take risks other people would not." in text


@pytest.mark.asyncio
async def test_danger_costs_health_every_step_without_an_environment(grounded):
    """The prompt promises it, so it must not depend on the environment model sending an update."""
    engine, _, _ = await grounded({}, [_person("Ada Lovelace", "bridge"), _person("Bo Ek", "safe_hill")], steps=2)
    health = {a.name: round(a.dynamic_state["health"], 1) for a in engine.agents.values()}
    assert health == {"Ada Lovelace": 9.0, "Bo Ek": 10.0}  # hazard 5: half a point per step


@pytest.mark.asyncio
async def test_the_seed_and_no_trait_decides_who_acts_first(monkeypatch, db_session):
    async def order(seed, **ada):
        engine = SimulationEngine(run_id="order", db_session=db_session)
        engine._run_seed = seed
        people = {n: type("P", (), {"name": n, **ada})() for n in ("Ada", "Bo", "Cy", "Di")}
        engine.agents = people
        return sorted(people, key=engine.place_in_line)

    assert await order(1) == await order(1, extraversion=10)
    assert len({tuple(await order(seed)) for seed in range(10)}) > 3
