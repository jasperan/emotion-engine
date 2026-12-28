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
- People in the next place hear what you say too. Nobody further away does.
- Say something new, or nothing at all. Do not repeat what was already said.
- Going to a place that is in danger costs you health. Do it only for a reason this person would have.
- Do one thing, now. Act the way this person would, not the way a hero would."""


def enabled(agent: Any) -> bool:
    """Whether *agent* is in a grounded run: the run decides, the setting is the default."""
    if agent.grounded is None:
        from emotionsim.core.config import get_settings

        return get_settings().grounded_agents_enabled is True
    return agent.grounded


#: Traits the identity prompt leaves out, as (low, high) sentences. Middling values say nothing.
_TRAITS = {
    "openness": ("You trust what you know. New ideas have to wait.", "You try things nobody has tried before."),
    "risk_tolerance": ("You avoid risk. You would rather wait than gamble.", "You take risks other people would not."),
    "empathy_level": ("Other people's pain does not move you much.", "Other people's pain reaches you at once."),
}


def character(persona: Any, goals: list[str]) -> str:
    """The rest of who somebody is: traits the identity prompt leaves out, and what they want."""
    lines = []
    for trait, (low, high) in _TRAITS.items():
        value = getattr(persona, trait, 5)
        if value <= 3 or value >= 7:
            lines.append(low if value <= 3 else high)
    if goals:
        lines.append("What you want: " + "; ".join(g.rstrip(".") for g in goals) + ".")
    return "\n".join(lines)


DISASTER_FORMAT = """Respond ONLY as JSON, no markdown, no extra text:
{
  "actions": [
    {
      "action_type": "environment_update",
      "target": "world_state",
      "parameters": {
        "hazard_level": <number 0-10>,
        "affected_locations": ["<every place that is in danger after this step>"]
      }
    }
  ],
  "message": {
    "content": "<what people see and hear, at most two short sentences>",
    "to_target": "broadcast",
    "message_type": "system"
  }
}

Rules:
- "hazard_level" moves by at most 2 per step.
- A place in danger stays in danger. Add a place when the disaster reaches it.
- Use the place names exactly as written.
- "content" tells what changed. When it says that a place floods, burns, breaks or is lost, that place
  must be in "affected_locations". Say nothing bad about any other place.
- You do not know where people are. Mention nobody."""


def disaster_identity(agent: Any) -> str:
    """System prompt of the environment."""
    kind = f"{agent.environment_type} " if agent.environment_type else ""
    return (
        f"You decide how a {kind}disaster develops, one step at a time. "
        f"It is dangerous, plausible and gets worse before it gets better.\n\n{DISASTER_FORMAT}"
    )


def disaster(agent: Any, world_state: dict[str, Any]) -> str:
    """What the environment is told. Not who is where: the disaster does not react to people."""
    places = world_state.get("locations", {})
    lines = [f"Step {world_state.get('current_step', 0)}."]
    if agent.situation:
        lines.append(f"\nThe situation: {agent.situation}")
    lines.append(f"\nHazard level now: {_number(world_state.get('hazard_level'), 0):g} of 10.")
    lines.append("\nPlaces:")
    for name, place in places.items():
        state = "in danger" if place.get("hazard_affected") else "out of danger"
        beside = ", ".join(place.get("nearby", [])) or "nothing"
        lines.append(f"- {name} ({state}), next to {beside}")
    if agent.told:
        lines.append("\nWhat happened so far:")
        lines += [f"- {entry}" for entry in agent.told[-HISTORY_TURNS:]]
    lines.append("\nWhat happens in this step?")
    return "\n".join(lines)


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

    held = world_state.get("_just_arrived") is True
    lines.append(
        "\nYou were brought here in this step, so you cannot go anywhere else until the next one. Next to here:"
        if held else "\nPlaces you can reach from here:"
    )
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
