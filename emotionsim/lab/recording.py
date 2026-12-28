"""The recording: one run as plain JSON, readable without EmotionSim.

Built from the engine's ``step_completed`` payloads while a run is going, or from the
same data stored in the database for a run that is over.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from emotionsim.lab.layout import place_positions

FORMAT = "emotionsim.recording"
VERSION = 1


class RecordingError(ValueError):
    """The file is not a recording this version can read."""


class Recorder:
    """Collects one run step by step."""

    def __init__(self, scenario: dict[str, Any], **run: Any) -> None:
        state = scenario["config"].get("initial_state", {})
        places = state.get("locations", {})
        positions = place_positions({n: p.get("nearby", []) for n, p in places.items()})
        self._people = [
            {
                "name": p["name"],
                "age": p["age"],
                "occupation": p["occupation"],
                "starts_at": p["location"],
                "health": p["health"],
                "stress": p["stress_level"],
                "traits": {
                    k: p[k] for k in (
                        "openness", "conscientiousness", "extraversion", "agreeableness",
                        "neuroticism", "leadership", "empathy_level", "risk_tolerance",
                    )
                },
            }
            for p in (t["persona"] for t in scenario["agent_templates"] if t["role"] == "human")
        ]
        self._names = {p["name"] for p in self._people}
        self._places = [
            {
                "name": name,
                "description": place.get("description", ""),
                "nearby": place.get("nearby", []),
                "danger": bool(place.get("hazard_affected")),
                "x": positions[name][0],
                "y": positions[name][1],
            }
            for name, place in places.items()
        ]
        self._run = {"scenario": scenario["name"], **run}
        self._hazard = state.get("hazard_level", 0)
        self._steps: list[dict[str, Any]] = []
        self._where = {p["name"]: p["starts_at"] for p in self._people}

    def add_step(self, payload: dict[str, Any]) -> None:
        """Record one ``step_completed`` payload."""
        world = payload.get("world_state") or {}
        people = {
            info["name"]: {
                "at": info.get("location", "unknown"),
                "health": round(float(info.get("health", 10)), 1),
                "stress": round(float(info.get("stress_level", 5)), 1),
            }
            for info in world.get("agents", {}).values()
            if info.get("role") == "human"
        }
        narration = [
            m["content"] for m in payload.get("messages") or []
            if m.get("from_agent_name") not in people and m.get("content")
        ]
        self._steps.append({
            "step": payload["step"],
            "hazard": world.get("hazard_level", 0),
            "danger": sorted(n for n, p in world.get("locations", {}).items() if p.get("hazard_affected")),
            "narration": " ".join(narration),
            "people": people,
            "turns": self._turns(payload.get("actions") or [], people),
        })
        self._where = {name: state["at"] for name, state in people.items()}

    def _turns(self, actions: list[dict[str, Any]], people: dict[str, Any]) -> list[dict[str, Any]]:
        """One entry per person who acted, in the order they acted."""
        turns = []
        helped: dict[str, str] = {}
        where = dict(self._where)  # follows people through the step
        moved: set[str] = set()  # one move each, so somebody who just arrived is not led on
        for action in actions:
            who, kind = action.get("agent_name"), action.get("action_type")
            if who not in people:
                continue
            if kind == "help" and action.get("target") in people:
                helped[who] = action["target"]
            elif kind == "cinematic":
                told = action.get("parameters") or {}
                start, end = where.get(who, told.get("location")), told.get("location")
                whom = helped.pop(who, None)
                led = whom is not None and start != end and where.get(whom) == start and whom not in moved
                for name in (who, whom) if led else (who,):
                    if where.get(name) != end:
                        where[name] = end
                        moved.add(name)
                turns.append({
                    "who": who,
                    "from": start,
                    "to": end,
                    "did": told.get("action") or "",
                    "said": told.get("speech"),
                    "thought": told.get("thought") or "",
                    "felt": str(told.get("emotion") or "").lower(),
                    "helped": whom,
                    "led": led,
                })
        return turns

    def finish(self, **run: Any) -> dict[str, Any]:
        """The finished recording."""
        return {
            "format": FORMAT,
            "version": VERSION,
            "run": {**self._run, **run},
            "hazard": self._hazard,
            "places": self._places,
            "people": self._people,
            "steps": self._steps,
        }


def save(recording: dict[str, Any], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(recording, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


def load(path: str | Path) -> dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise RecordingError(f"Cannot read {path}: {exc.strerror}") from exc
    except ValueError as exc:
        raise RecordingError(f"{path} is not JSON: {exc}") from exc
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise RecordingError(f"{path} is not an EmotionSim recording.")
    if data.get("version") != VERSION:
        raise RecordingError(f"{path} uses recording version {data.get('version')}; this EmotionSim reads {VERSION}.")
    return data


async def from_database(db: Any, run_id: str) -> dict[str, Any] | None:
    """Rebuild the recording of a stored run, or None when no run has that id (or id prefix)."""
    if not run_id:
        return None
    from sqlalchemy import select

    from emotionsim.models.message import Message
    from emotionsim.models.run import Run
    from emotionsim.models.scenario import Scenario
    from emotionsim.models.step import Step
    from emotionsim.scenarios.library import scenario_dict

    found = (await db.execute(select(Run).where(Run.id.startswith(run_id, autoescape=True)).limit(2))).scalars().all()
    if not found:
        return None
    if len(found) > 1:
        raise RecordingError(f"Several runs start with '{run_id}'. Write more of the id.")
    run = found[0]
    known = {k: run.record[k] for k in ("backend", "model", "grounded") if k in run.record}
    # Runs of earlier versions did not keep the scenario they ran: show it as it is now.
    scenario = run.record.get("scenario") or scenario_dict(await db.get(Scenario, run.scenario_id))
    recorder = Recorder(scenario, id=run.id, seed=run.seed, **known)
    steps = (await db.execute(select(Step).where(Step.run_id == run.id).order_by(Step.step_index))).scalars().all()
    messages = (await db.execute(select(Message).where(Message.run_id == run.id).order_by(Message.timestamp))).scalars().all()
    for step in steps:
        agents = step.state_snapshot.get("agents", {})
        recorder.add_step({
            "step": step.step_index,
            "world_state": step.state_snapshot,
            "actions": step.actions,
            "messages": [
                {"from_agent_name": agents.get(m.from_agent_id, {}).get("name"), "content": m.content}
                for m in messages if m.step_index == step.step_index
            ],
        })
    return recorder.finish()
