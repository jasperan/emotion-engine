"""A generated scenario says what kind of disaster it is and where the danger is."""
from __future__ import annotations

import copy
import json
from types import SimpleNamespace

import pytest

from emotionsim.scenarios.generator import ScenarioGenerator
from emotionsim.scenarios.storage import load_scenario, save_scenario

ANSWER = {
    "name": "Tremor", "description": "The ground shakes.", "environment_type": "earthquake",
    "world_config": {"name": "Town", "initial_state": {"hazard_level": 6, "locations": {
        "school": {"description": "Cracked walls", "nearby": ["park"], "hazard_affected": True},
        "park": {"description": "Open grass", "nearby": ["school"], "hazard_affected": False},
    }}},
    "personas": [{"name": "Ada Ruiz", "age": 40, "sex": "female", "occupation": "Environmental engineer", "location": "school"}],
}


def _generator(*answers: dict) -> ScenarioGenerator:
    generator, left = ScenarioGenerator(), list(answers)

    async def generate(**_):
        return SimpleNamespace(content=json.dumps(left.pop(0)))

    generator._client = SimpleNamespace(generate=generate)
    return generator


@pytest.mark.asyncio
async def test_the_kind_of_disaster_and_the_danger_reach_the_file(tmp_path):
    made = await _generator(ANSWER).generate("earthquake in a town", persona_count=1)
    for scenario in (made, load_scenario(save_scenario(made, directory=tmp_path))):
        environment, ada = scenario.agent_templates
        assert (environment.role, environment.environment_type) == ("environment", "earthquake")
        assert (ada.role, ada.persona.occupation) == ("human", "Environmental engineer")
        places = scenario.config.initial_state["locations"]
        assert {name for name, place in places.items() if place["hazard_affected"]} == {"school"}


@pytest.mark.asyncio
@pytest.mark.parametrize("danger, kind", [(False, "earthquake"), ("true", "earthquake"), (None, "earthquake"), (True, "")])
async def test_an_answer_without_them_is_asked_for_again(danger, kind):
    bad = copy.deepcopy(ANSWER)
    bad["environment_type"] = kind
    bad["world_config"]["initial_state"]["locations"]["school"]["hazard_affected"] = danger
    assert (await _generator(bad, ANSWER).generate("earthquake", persona_count=1)).name == "Tremor"
    with pytest.raises(ValueError, match="Failed to generate"):
        await _generator(bad).generate("earthquake", persona_count=1, max_retries=1)
