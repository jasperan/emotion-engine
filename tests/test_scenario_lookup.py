"""One rule for finding a scenario by name: the whole name wins, and half a name must fit only one."""
from __future__ import annotations

import pytest

from emotionsim import cli
from emotionsim.models.scenario import Scenario
from emotionsim.scenarios.library import save_missing_builtins, scenario_dict
from emotionsim.scenarios.rising_flood import create_rising_flood_scenario


@pytest.fixture
async def db(db_session, monkeypatch):
    """What `run` and `whatif` both see: this database and no generated files."""
    class Opened:
        async def __aenter__(self):
            return db_session

        async def __aexit__(self, *exc):
            pass

    monkeypatch.setattr(cli, "database", Opened)
    monkeypatch.setattr("emotionsim.scenarios.storage.load_generated_scenarios", lambda: [])
    return db_session


async def _save(db, name: str, description: str = "mine") -> Scenario:
    row = Scenario(**{**scenario_dict(create_rising_flood_scenario()), "name": name, "description": description})
    db.add(row)
    await db.commit()
    return row


@pytest.mark.asyncio
@pytest.mark.parametrize("name, query", [("Flood", "flood"), ("3", "3")])
async def test_a_whole_saved_name_wins_over_part_of_a_builtin_and_over_a_number(db, name, query):
    await save_missing_builtins(db)
    await _save(db, name)
    assert (await cli.find_scenario(db, query)).name == name
    assert (await cli._scenario_to_change(query))["name"] == name


@pytest.mark.asyncio
async def test_part_of_a_name_that_fits_a_builtin_and_a_saved_one_lists_both(db):
    mine = await _save(db, "Flood in the valley")
    for find in (cli.find_scenario(db, "flood"), cli._scenario_to_change("flood")):
        with pytest.raises(cli.Failure) as refused:
            await find
        assert "Rising Flood (built-in)" in refused.value.message
        assert f"Flood in the valley (saved, id {mine.id})" in refused.value.message
    assert (await cli._scenario_to_change("valley"))["name"] == "Flood in the valley"


@pytest.mark.asyncio
async def test_whatif_takes_a_builtin_as_it_ships_unless_given_an_id(db):
    edited = await _save(db, "Rising Flood", "edited")
    for query in ("Rising Flood", "rising"):
        assert (await cli._scenario_to_change(query))["description"] != "edited"
    assert (await cli._scenario_to_change(edited.id))["description"] == "edited"
    assert (await cli.find_scenario(db, "rising")).id == edited.id
