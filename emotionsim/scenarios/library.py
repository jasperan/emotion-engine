"""Scenarios in the database: how the built-in ones get there, under one name."""
from __future__ import annotations

import copy
import re
from typing import Any

from sqlalchemy import select, update

from emotionsim.models.scenario import Scenario
from emotionsim.scenarios.defaults import DEFAULT_SCENARIOS

#: Names of built-in scenarios that earlier versions saved differently, next to today's.
FORMER_NAMES = {
    "Alien Signal": "First Contact: Alien Signal",
    "Iceland Volcano": "Volcanic Eruption Warning",
    "Sinking Ship": "Sinking Cruise Ship",
}


def scenario_dict(source: Any) -> dict[str, Any]:
    """Independent copy of a scenario (database row, ScenarioCreate or dict) as plain data."""
    if isinstance(source, dict):
        found = {k: source.get(k) for k in ("name", "description", "config", "agent_templates")}
    elif isinstance(source, Scenario):
        found = {
            "name": source.name, "description": source.description,
            "config": source.config, "agent_templates": source.agent_templates,
        }
    else:
        return source.model_dump()
    return {**copy.deepcopy(found), "description": found["description"] or ""}


def models_named(agent_templates: list[dict[str, Any]]) -> list[str]:
    """Models the people and the environment of a scenario ask for."""
    return list(dict.fromkeys(t["model_id"] for t in agent_templates if t.get("model_id")))


def scenario_row(source: Any) -> Scenario:
    """Unsaved database row for a built-in or generated scenario."""
    return Scenario(**scenario_dict(source))


def current_name(saved: str) -> str | None:
    """Today's name of a built-in that an earlier version saved as e.g. "Sinking Ship (12 agents)"."""
    match = re.fullmatch(r"(.+) \(\d+ agents\)", saved)
    name = match and FORMER_NAMES.get(match[1], match[1])
    return name if name in DEFAULT_SCENARIOS else None


async def rename_former_builtins(db: Any) -> None:
    """Give built-ins saved by earlier versions today's name, unless something has it already."""
    public = (await db.execute(
        select(Scenario.id, Scenario.name).where(Scenario.tenant_id.is_(None)).order_by(Scenario.created_at)
    )).all()
    taken = {name for _, name in public}
    changed = False
    for id_, saved in public:
        name = current_name(saved)
        if name and name not in taken:
            taken.add(name)
            changed = True
            await db.execute(update(Scenario).where(Scenario.id == id_).values(name=name))
    if changed:
        await db.commit()


async def save_missing_builtins(db: Any) -> int:
    """Save the built-in scenarios whose name nothing public has yet; returns how many."""
    await rename_former_builtins(db)
    taken = set((await db.execute(select(Scenario.name).where(Scenario.tenant_id.is_(None)))).scalars())
    new = [create() for name, create in DEFAULT_SCENARIOS.items() if name not in taken]
    db.add_all([scenario_row(scenario) for scenario in new])
    await db.commit()
    return len(new)
