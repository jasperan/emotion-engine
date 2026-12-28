"""Who is in a scenario, and the one thing you change about it."""
from __future__ import annotations

import copy
import re
from typing import Any

from emotionsim.scenarios.defaults import DEFAULT_SCENARIOS

#: Persona fields ``--set`` accepts. Traits run from 1 to 10.
TRAITS = (
    "openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism",
    "risk_tolerance", "empathy_level", "leadership", "stress_level", "health",
)


class CastError(ValueError):
    """The scenario, person or change named by the user does not exist."""


def builtin_scenario(query: str) -> dict[str, Any]:
    """Built-in scenario whose name contains *query* (case-insensitive)."""
    matches = [name for name in DEFAULT_SCENARIOS if query.lower() in name.lower()]
    exact = [name for name in matches if _plain(name).lower() == query.lower()]
    matches = exact or matches
    if len(matches) != 1:
        what = "No built-in scenario matches" if not matches else "Several scenarios match"
        options = ", ".join(_plain(n) for n in (matches or DEFAULT_SCENARIOS))
        raise CastError(f"{what} '{query}'. Choose one of: {options}")
    scenario = DEFAULT_SCENARIOS[matches[0]]()
    return {
        "name": _plain(matches[0]),
        "description": scenario.description,
        "config": scenario.config.model_dump(),
        "agent_templates": [t.model_dump() for t in scenario.agent_templates],
    }


def distinct_people(scenario: dict[str, Any]) -> dict[str, Any]:
    """Copy of *scenario* without cloned people, everybody under their own name.

    Built-in scenarios fill up to a head count by repeating personas ("Dr. Sarah Chen #1"
    and "Dr. Sarah Chen #9"). Two copies of one person make "who helped whom" unreadable.
    """
    scenario = copy.deepcopy(scenario)
    seen: set[str] = set()
    templates = []
    for template in scenario["agent_templates"]:
        if template["role"] == "human":
            name = re.sub(r"\s*#\d+$", "", template["persona"]["name"])
            if name in seen:
                continue
            seen.add(name)
            template["name"] = template["persona"]["name"] = name
        templates.append(template)
    scenario["agent_templates"] = templates
    return scenario


def people(scenario: dict[str, Any]) -> list[dict[str, Any]]:
    """Personas of the people in the scenario."""
    return [t["persona"] for t in scenario["agent_templates"] if t["role"] == "human"]


def find_person(scenario: dict[str, Any], query: str) -> str:
    """Full name of the one person whose name contains *query*."""
    names = [p["name"] for p in people(scenario)]
    matches = [n for n in names if query.strip().lower() in n.lower()]
    if len(matches) != 1:
        what = "Nobody is called" if not matches else "Several people match"
        raise CastError(f"{what} '{query}'. People: {', '.join(matches or names)}")
    return matches[0]


def remove_person(scenario: dict[str, Any], query: str) -> tuple[dict[str, Any], str]:
    """(scenario without that person, sentence describing the change)."""
    name = find_person(scenario, query)
    changed = copy.deepcopy(scenario)
    changed["agent_templates"] = [
        t for t in changed["agent_templates"]
        if t["role"] != "human" or t["persona"]["name"] != name
    ]
    if len(people(changed)) < 2:
        raise CastError("At least two people have to stay in the scenario.")
    return changed, f"without {name}"


def set_trait(scenario: dict[str, Any], assignment: str) -> tuple[dict[str, Any], str]:
    """Apply ``"Name.trait=value"``; returns (changed scenario, sentence describing it)."""
    match = re.fullmatch(r"\s*(.+)\.(\w+)\s*=\s*(\S+)\s*", assignment)
    if not match:
        raise CastError(f"Cannot read '{assignment}'. Write it as \"Name.trait=value\", e.g. \"Victor.neuroticism=2\".")
    query, trait, raw = match.groups()
    name = find_person(scenario, query)
    changed = copy.deepcopy(scenario)
    persona = next(p for p in people(changed) if p["name"] == name)

    if trait == "location":
        places = changed["config"]["initial_state"]["locations"]
        if raw not in places:
            raise CastError(f"No place called '{raw}'. Places: {', '.join(places)}")
        before, persona["location"] = persona["location"], raw
        return changed, f"{name} starts at {raw} instead of {before}"
    if trait not in TRAITS:
        raise CastError(f"Unknown trait '{trait}'. Traits: {', '.join(TRAITS)}, location")
    if not raw.isdigit() or not 1 <= int(raw) <= 10:
        raise CastError(f"{trait} runs from 1 to 10, got '{raw}'.")
    before, persona[trait] = persona[trait], int(raw)
    return changed, f"{name}: {trait.replace('_', ' ')} {raw} instead of {before}"


def _plain(name: str) -> str:
    return re.sub(r"\s*\(\d+ agents\)$", "", name)
