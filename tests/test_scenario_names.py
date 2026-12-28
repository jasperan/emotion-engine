"""A built-in scenario has one name: the one in the README."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
from sqlalchemy import select

from emotionsim import cli
from emotionsim.api.seed import seed_rising_flood
from emotionsim.lab import cast
from emotionsim.models.scenario import Scenario
from emotionsim.scenarios.defaults import DEFAULT_SCENARIOS
from emotionsim.scenarios.library import FORMER_NAMES, rename_former_builtins, save_missing_builtins, scenario_row

README = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
README_ROWS = re.findall(r"^\| ([^|]+?) \| (\d+) \|", README.split("## Scenarios")[1].split("\n## ")[0], re.M)
FORMER = {new: old for old, new in FORMER_NAMES.items()}


async def _names(db) -> list[str]:
    return sorted((await db.execute(select(Scenario.name))).scalars())


def test_the_readme_lists_every_builtin():
    assert sorted(name for name, _ in README_ROWS) == sorted(DEFAULT_SCENARIOS)
    assert {name: create().name for name, create in DEFAULT_SCENARIOS.items()} == {name: name for name in DEFAULT_SCENARIOS}


@pytest.mark.asyncio
@pytest.mark.parametrize("name,people", README_ROWS)
async def test_every_readme_name_works_in_run_and_whatif(db_session, name, people):
    assert (await cli.find_scenario(db_session, name)).name == name
    scenario = cast.distinct_people(await cli._scenario_to_change(name))
    assert (scenario["name"], len(cast.people(scenario))) == (name, int(people))


@pytest.mark.asyncio
async def test_a_database_of_an_earlier_version_gets_the_new_names_and_no_copies(db_session):
    for name, create in DEFAULT_SCENARIOS.items():
        row = scenario_row(create())
        row.name = f"{FORMER.get(name, name)} (12 agents)"
        db_session.add(row)
    db_session.add(Scenario(name="My Flood (12 agents)", description="", config={}, agent_templates=[]))
    await db_session.commit()

    assert await save_missing_builtins(db_session) == 0
    assert await _names(db_session) == sorted([*DEFAULT_SCENARIOS, "My Flood (12 agents)"])
    assert (await cli.find_scenario(db_session, "Sinking Cruise Ship")).name == "Sinking Cruise Ship"
    assert (await seed_rising_flood(db_session))["status"] == "exists"
    assert len(await _names(db_session)) == len(DEFAULT_SCENARIOS) + 1


@pytest.mark.asyncio
async def test_an_old_copy_next_to_the_new_one_keeps_its_name(db_session):
    db_session.add_all(
        Scenario(name=name, description="", config={}, agent_templates=[])
        for name in ("Rising Flood", "Rising Flood (10 agents)")
    )
    await db_session.commit()
    await rename_former_builtins(db_session)
    assert await _names(db_session) == ["Rising Flood", "Rising Flood (10 agents)"]


@pytest.mark.asyncio
async def test_the_first_run_saves_all_builtins_like_the_server_does(db_session):
    """`run` and then `dev` in the same folder: the dashboard must not offer one scenario only."""
    await cli.find_scenario(db_session, "Rising Flood")
    assert await _names(db_session) == sorted(DEFAULT_SCENARIOS)


@pytest.mark.asyncio
async def test_a_whole_name_wins_over_a_longer_one(db_session):
    db_session.add(Scenario(name="A Rising Flood by night", description="", config={}, agent_templates=[]))
    await db_session.commit()
    assert (await cli.find_scenario(db_session, "rising flood")).name == "Rising Flood"
