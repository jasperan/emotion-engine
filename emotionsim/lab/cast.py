"""Who is in a scenario, and the one thing you change about it."""
from __future__ import annotations

import copy
import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from emotionsim.agents import grounded
from emotionsim.agents.human import HumanAgent
from emotionsim.scenarios.defaults import DEFAULT_SCENARIOS
from emotionsim.scenarios.library import scenario_dict
from emotionsim.schemas.persona import Persona
from emotionsim.schemas.scenario import ScenarioCreate

#: Persona fields ``--set`` accepts. Traits run from 1 to 10.
TRAITS = (
    "openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism",
    "risk_tolerance", "empathy_level", "leadership", "stress_level", "health",
)


class CastError(ValueError):
    """The scenario, person or change named by the user does not exist."""


def match_name(query: str, names: Iterable[str]) -> list[str]:
    """The names that equal *query*, or else those that contain it (case-insensitive)."""
    names = list(names)
    wanted = query.strip().lower()
    return [n for n in names if n.lower() == wanted] or [n for n in names if wanted in n.lower()]


def builtin_scenario(query: str) -> dict[str, Any]:
    """Built-in scenario whose name contains *query* (case-insensitive)."""
    matches = match_name(query, DEFAULT_SCENARIOS)
    if len(matches) != 1:
        what = "No built-in scenario matches" if not matches else "Several scenarios match"
        raise CastError(f"{what} '{query}'. Choose one of: {', '.join(matches or DEFAULT_SCENARIOS)}")
    return scenario_dict(DEFAULT_SCENARIOS[matches[0]]())


def scenario_file(path: str | Path) -> dict[str, Any]:
    """Scenario in a JSON file: ``name``, ``description``, ``config`` and ``agent_templates``.

    That is what GET /api/scenarios/{id} returns and what generated scenarios are saved as.
    """
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise CastError(f"Cannot read {path}: {exc.strerror}") from exc
    except ValueError as exc:
        raise CastError(f"{path} is not JSON: {exc}") from exc
    return checked_scenario(data, str(path))


def checked_scenario(data: Any, origin: str) -> dict[str, Any]:
    """*data* as a complete scenario somebody can be changed in, or a CastError that names *origin*."""
    try:
        scenario = ScenarioCreate.model_validate(data).model_dump()
    except ValidationError as exc:
        first = exc.errors()[0]
        where = ".".join(str(part) for part in first["loc"])
        raise CastError(f"{origin} is not a scenario: {where + ': ' if where else ''}{first['msg']}") from exc
    humans = [t for t in scenario["agent_templates"] if t["role"] == "human"]
    unknown = [t["name"] for t in humans if not t["persona"]]
    if unknown:
        raise CastError(f"{origin} does not say who {unknown[0]} is: a person needs a persona.")
    names = [p["name"] for p in people(scenario)]
    twice = [n for n in names if names.count(n) > 1]
    if twice:
        raise CastError(f"{origin} has two people called {twice[0]}. Give them different names.")
    return scenario


def distinct_people(scenario: dict[str, Any]) -> dict[str, Any]:
    """Copy of *scenario* without cloned people, everybody under their own name.

    Built-in scenarios fill up to a head count by repeating personas ("Dr. Sarah Chen #1"
    and "Dr. Sarah Chen #9", who differ in age only). Two copies of one person make "who
    helped whom" unreadable. Different people who share a name keep their number.
    """
    scenario = copy.deepcopy(scenario)
    seen: dict[str, dict[str, Any]] = {}
    written = {p["name"] for p in people(scenario)}
    templates = []
    for template in scenario["agent_templates"]:
        if template["role"] == "human":
            persona = template["persona"]
            name = re.sub(r"\s*#\d+$", "", persona["name"])
            character = {k: v for k, v in persona.items() if k not in ("name", "age")}
            if seen.get(name) == character:
                continue
            if name not in seen and (name not in written or name == persona["name"]):
                seen[name] = character
                template["name"] = persona["name"] = name
        templates.append(template)
    scenario["agent_templates"] = templates
    return scenario


def people(scenario: dict[str, Any]) -> list[dict[str, Any]]:
    """Personas of the people in the scenario."""
    return [t["persona"] for t in scenario["agent_templates"] if t["role"] == "human"]


def find_person(scenario: dict[str, Any], query: str) -> str:
    """Full name of the one person whose name contains *query*."""
    names = [p["name"] for p in people(scenario)]
    matches = match_name(query, names)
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
        places = changed["config"]["initial_state"].get("locations", {})
        if raw not in places:
            raise CastError(f"No place called '{raw}'. Places: {', '.join(places)}")
        before, persona["location"] = persona["location"], raw
        return changed, f"{name} starts at {raw} instead of {before}"
    if trait not in TRAITS:
        raise CastError(f"Unknown trait '{trait}'. Traits: {', '.join(TRAITS)}, location")
    if not raw.isdigit() or not 1 <= int(raw) <= 10:
        raise CastError(f"{trait} runs from 1 to 10, got '{raw}'.")
    before, persona[trait] = persona[trait], int(raw)
    if trait not in ("stress_level", "health") and _identity(persona) == _identity({**persona, trait: before}):
        raise CastError(
            f"{trait} {raw} reads the same to the model as {before}: it is told whether a trait is "
            "low (1 to 3), middling (4 to 6) or high (7 to 10)."
        )
    return changed, f"{name}: {trait.replace('_', ' ')} {raw} instead of {before}"


def _identity(persona: dict[str, Any]) -> str:
    """What the model is told about who this person is."""
    person = HumanAgent(name=persona["name"], persona=Persona.model_validate(persona))
    return f"{person._identity_prompt()}\n{grounded.character(person.persona, person.goals)}"
