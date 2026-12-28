"""What one person can perceive, written as prompt text (GROUNDED_AGENTS_ENABLED).

The default think/plan prompts paste the raw world state: internal ids, places nobody has
discovered yet and everybody's whereabouts, in several thousand tokens. In grounded mode a
person reads only what they could know: the place they stand in, who is with them, what they
can see next door, what they heard, what just happened to them and what they did before.
"""
from __future__ import annotations

import re
from typing import Any

#: How many of their own past turns a person is reminded of.
HISTORY_TURNS = 3
#: How many lines of speech a person can keep in mind.
SPEECH_LINES = 8

ACT_FORMAT = """Respond ONLY as JSON, no markdown, no extra text:
{
  "thought": "<what matters most to you right now, and why, one sentence>",
  "move_to": <null to stay, or "a place you can reach from here">,
  "helps": <null, or "full name" if you physically help one person who is here with you>,
  "action": "<how that looks, one sentence that starts with your first name>",
  "speech": <null, or "only the words you say out loud, at most 20 words">,
  "emotion": "<one word: what you feel most>",
  "stress_level": <1-10 integer>,
  "plan": "<what you want to do after this, one short sentence>"
}

Rules:
- You know only what is written below. Do not invent people, places or equipment.
- You can touch, hold, carry or help only the people listed under "Here with you".
- If you help someone and also move, they come with you.
- "action" shows the decision you made in "move_to" and "helps", nothing else.
- People in the next place hear you if you shout. Nobody further away does.
- Say something new, or nothing at all. Do not repeat what was already said.
- Going to a place that is in danger costs you health. Do it only for a reason this person would have.
- Do one thing, now. Act the way this person would, not the way a hero would."""


def enabled(agent: Any) -> bool:
    """Whether *agent* is in a grounded run: the run decides, the setting is the default."""
    if agent.grounded is None:
        from emotionsim.core.config import get_settings

        return get_settings().grounded_agents_enabled is True
    return agent.grounded


def place_label(name: str) -> str:
    """``safe_hill`` reads as ``safe hill`` in prose."""
    return name.replace("_", " ")


def condition(info: dict[str, Any]) -> str:
    """How somebody looks from the outside."""
    health = _number(info.get("health"), 10)
    stress = _number(info.get("stress_level"), 5)
    if health <= 0:
        return "unresponsive"
    body = "badly hurt" if health <= 3 else "hurt" if health <= 6 else ""
    mind = "panicking" if stress >= 9 else "very frightened" if stress >= 7 else "tense" if stress >= 5 else "calm"
    return f"{body}, {mind}" if body else mind


def situation(agent: Any, world_state: dict[str, Any], messages: list[dict[str, Any]]) -> str:
    """The scene as *agent* experiences it."""
    people = {
        aid: info for aid, info in world_state.get("agents", {}).items()
        if info.get("role") == "human"
    }
    cast: dict[str, str] = world_state.get("_cast") or {}
    places = world_state.get("locations", {})
    here = agent.dynamic_state.get("location", "unknown")
    place = places.get(here, {})
    first_names = {part for info in people.values() for part in _name_parts(info.get("name", ""))}

    lines = [f"Step {world_state.get('current_step', 0)}."]

    if agent.grounded_history:
        lines.append("What you did before:")
        lines += [f"- {entry}" for entry in agent.grounded_history[-HISTORY_TURNS:]]
    if agent._action_feedback:
        lines.append("\nWhat happened to you since then:")
        lines += [f"- {note}" for note in agent._action_feedback]

    news = [m for m in messages if m.get("from_agent") not in people and m.get("content")]
    if news:
        lines.append("\nWhat is happening around you:\n" + news[-1]["content"].strip())
    heard = [m for m in messages if m.get("from_agent") in people and m.get("content")]
    if heard:
        lines.append("\nWhat you heard since your last turn:")
        for m in heard[-SPEECH_LINES:]:
            origin = m.get("location")
            shout = f" (shouting from the {place_label(origin)})" if origin and origin != here else ""
            lines.append(f'- {m.get("from_agent_name")}{shout}: "{m["content"].strip()}"')

    # Last, so that it outweighs anything remembered: where things stand right now.
    lines.append(f"\nNow you are at the {place_label(here)}.")
    about = _without_people(place.get("description", ""), first_names)
    if about:
        lines.append(about)
    noticed = [n for n in place.get("observations", []) if not _mentions(n, first_names)]
    if noticed:
        lines.append("You notice: " + "; ".join(noticed) + ".")
    lines.append(
        "This place is in danger: every step you stay costs you health."
        if place.get("hazard_affected") else "This place is out of danger: nothing happens to you while you stay."
    )
    lines.append(
        f"You: health {_number(agent.dynamic_state.get('health'), 10):.0f}/10, "
        f"stress {_number(agent.dynamic_state.get('stress_level'), 5):.0f}/10."
    )
    if agent.grounded_plan:
        lines.append(f"Your plan was: {agent.grounded_plan}")

    lines.append("\nPlaces you can reach from here:")
    for name in place.get("nearby", []):
        there = [
            f"{info.get('name')} ({condition(info)})"
            for info in people.values() if info.get("location") == name
        ]
        safety = "in danger, costs health" if places.get(name, {}).get("hazard_affected") else "out of danger"
        lines.append(f"- {place_label(name)} ({safety}): {', '.join(there) or 'nobody in sight'}")

    company = [
        f"- {info.get('name')} ({cast.get(aid, 'a stranger')}): {condition(info)}"
        for aid, info in people.items()
        if aid != agent.id and info.get("location") == here
    ]
    lines.append("\nHere with you:")
    lines += company or ["- nobody. You are alone here."]
    lines.append("\nWhat do you do?")

    return "\n".join(lines)


def remember_turn(agent: Any, step: int, place: str) -> None:
    """Add the turn just taken to the person's own history and drop consumed feedback."""
    turn = getattr(agent, "_last_cinematic", {}) or {}
    # Not what they said: a small model reads its own last line and says it again.
    entry = f"step {step}, {place_label(place)}: {turn.get('action') or 'you waited.'}"
    agent.grounded_plan = turn.get("plan") or ""
    agent.grounded_history.append(entry)
    del agent.grounded_history[:-HISTORY_TURNS]
    agent._action_feedback.clear()


def spoken_words(speech: str) -> str:
    """The words themselves, when a model writes ``Ada shouts, "Run!"`` as speech."""
    reported = re.match(r"""(?i)^[^"“]{0,60}\b(?:says?|shouts?|yells?|screams?|whispers?)\b[^"“']{0,20}["“'](.+)["”']\.?$""", speech)
    return reported.group(1).strip() if reported else speech


def people_report(world_state: dict[str, Any]) -> str:
    """Who is where and in what shape, for the environment agent."""
    rows = [
        f"- {info.get('name')}: {place_label(info.get('location', 'unknown'))}, "
        f"health {_number(info.get('health'), 10):.0f}/10, {condition(info)}"
        for info in world_state.get("agents", {}).values()
        if info.get("role") == "human"
    ]
    return "\n".join(rows)


def _number(value: Any, fallback: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(fallback)


def _name_parts(name: str) -> set[str]:
    parts = re.findall(r"[^\W\d_][\w'-]+", name)
    return {p for p in parts if len(p) > 2}


def _mentions(text: str, names: set[str]) -> bool:
    return bool(names & set(re.findall(r"[\w'-]+", text)))


def _without_people(text: str, names: set[str]) -> str:
    """Drop sentences that place somebody by name: they are only true on step one."""
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
    kept: list[str] = []
    for sentence in sentences:
        # "Dr. Chen can treat..." splits after the title: glue it back before judging.
        if kept and re.search(r"\b(Dr|Mr|Mrs|Ms|St)\.$", kept[-1]):
            kept[-1] += " " + sentence
        else:
            kept.append(sentence)
    return " ".join(s for s in kept if not _mentions(s, names))
