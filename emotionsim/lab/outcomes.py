"""What happened to people in a run.

Computed only from recorded positions, health, stress and help that took place. No model
judges anything here, so anybody can check a number against the recording.
"""
from __future__ import annotations

from statistics import mean
from typing import Any


def outcomes(recording: dict[str, Any]) -> dict[str, Any]:
    steps, cast = recording["steps"], recording["people"]
    in_danger = {p["name"] for p in recording["places"] if p["danger"]}
    where = {p["name"]: p["starts_at"] for p in cast}
    started_safe = sum(at not in in_danger for at in where.values())

    helped: list[dict[str, Any]] = []
    into_danger: list[dict[str, Any]] = []
    spoke: set[str] = set()
    for step in steps:
        for turn in step["turns"]:
            if turn["said"]:
                spoke.add(turn["who"])
            if turn["helped"]:
                helped.append({
                    "step": step["step"], "who": turn["who"], "whom": turn["helped"],
                    "led_from": turn["from"] if turn["led"] else None,
                    "led_to": turn["to"] if turn["led"] else None,
                })
            if turn["from"] not in in_danger and turn["to"] in in_danger:
                into_danger.append({
                    "step": step["step"], "who": turn["who"], "from": turn["from"], "to": turn["to"],
                })
        in_danger = set(step["danger"])

    end = steps[-1]["people"] if steps else {
        p["name"]: {"at": p["starts_at"], "health": p["health"], "stress": p["stress"]} for p in cast
    }
    company: dict[str, int] = {}
    for state in end.values():
        company[state["at"]] = company.get(state["at"], 0) + 1
    return {
        "people": len(end),
        "steps": len(steps),
        "out_of_danger_start": started_safe,
        "out_of_danger_end": sum(s["at"] not in in_danger for s in end.values()),
        "in_danger_at_end": sorted(n for n, s in end.items() if s["at"] in in_danger),
        "alone_at_end": sorted(n for n, s in end.items() if company[s["at"]] == 1),
        "unresponsive": sorted(n for n, s in end.items() if s["health"] <= 0),
        "health_start": round(mean(p["health"] for p in cast), 1),
        "health_end": round(mean(s["health"] for s in end.values()), 1),
        "stress_start": round(mean(p["stress"] for p in cast), 1),
        "stress_end": round(mean(s["stress"] for s in end.values()), 1),
        "help": helped,
        "went_into_danger": into_danger,
        "never_spoke": sorted(set(end) - spoke),
    }


#: What is counted, in the order people ask.
ROWS = (
    ("out of danger at the end", lambda o: o["out_of_danger_end"]),
    ("average health at the end", lambda o: o["health_end"]),
    ("average stress at the end", lambda o: o["stress_end"]),
    ("times somebody helped somebody", lambda o: len(o["help"])),
    ("times somebody was led to another place", lambda o: sum(h["led_to"] is not None for h in o["help"])),
    ("times somebody walked into danger", lambda o: len(o["went_into_danger"])),
    ("people alone at the end", lambda o: len(o["alone_at_end"])),
)


def rows(columns: list[list[dict[str, Any]]]) -> list[tuple[str, list[str]]]:
    """(label, one value per column) for a table. A column of several runs shows their average."""
    def cell(runs: list[dict[str, Any]], count: Any) -> str:
        return f"{round(mean(count(r) for r in runs), 1):g}"

    table = [(label, [cell(runs, count) for runs in columns]) for label, count in ROWS]
    label, safe = table[0]
    # Without a share, 5.6 of 8 and 5 of 7 look different; they are 70% and 71%.
    table[0] = (label, [
        f"{n} of {cell(runs, lambda o: o['people'])}"
        f" ({sum(o['out_of_danger_end'] for o in runs) / sum(o['people'] for o in runs):.0%})"
        for n, runs in zip(safe, columns)
    ])
    return table
