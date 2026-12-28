"""What happened to people in a run.

Counted from recorded positions, health, stress and help that took place, so anybody can check
a number against the recording. Which places are in danger is the environment model's decision.
"""
from __future__ import annotations

from math import sqrt
from statistics import mean, stdev
from typing import Any


def outcomes(recording: dict[str, Any], among: set[str] | None = None) -> dict[str, Any]:
    """Outcomes of the people named in *among*, or of everybody.

    Two runs with a different cast are only comparable over the people who are in both.
    """
    steps = recording["steps"]
    cast = [p for p in recording["people"] if among is None or p["name"] in among]
    counted = {p["name"] for p in cast}
    in_danger = {p["name"] for p in recording["places"] if p["danger"]}
    where = {p["name"]: p["starts_at"] for p in cast}
    started_safe = sum(at not in in_danger for at in where.values())

    helped: list[dict[str, Any]] = []
    into_danger: list[dict[str, Any]] = []
    spoke: set[str] = set()
    for step in steps:
        for turn in step["turns"]:
            if turn["who"] not in counted:
                continue
            if turn["said"]:
                spoke.add(turn["who"])
            if turn["helped"] in counted:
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

    everybody = steps[-1]["people"] if steps else {
        p["name"]: {"at": p["starts_at"], "health": p["health"], "stress": p["stress"]} for p in recording["people"]
    }
    end = {name: state for name, state in everybody.items() if name in counted}
    company: dict[str, int] = {}
    for state in everybody.values():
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
    ("average stress, by the model's own account", lambda o: o["stress_end"]),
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
    table[0] = (label, [f"{n} of {cell(runs, lambda o: o['people'])}" for n, runs in zip(safe, columns)])
    return table


#: Two-sided 95% points of Student's t for 1 to 30 degrees of freedom.
_T95 = (
    12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26, 2.23, 2.20, 2.18, 2.16, 2.14, 2.13,
    2.12, 2.11, 2.10, 2.09, 2.09, 2.08, 2.07, 2.07, 2.06, 2.06, 2.06, 2.05, 2.05, 2.05, 2.04,
)


def paired_difference(before: list[float], after: list[float]) -> tuple[float, float, float]:
    """(mean change, low, high): the 95% interval of the mean difference between paired runs."""
    changes = [b - a for a, b in zip(before, after, strict=True)]
    middle = mean(changes)
    n = len(changes)
    margin = _T95[min(n - 1, 30) - 1] * stdev(changes) / sqrt(n)
    return middle, middle - margin, middle + margin


def differences(before: list[dict[str, Any]], after: list[dict[str, Any]]) -> list[tuple[float, float, float]]:
    """One paired difference per row of ``ROWS``."""
    return [paired_difference([count(o) for o in before], [count(o) for o in after]) for _, count in ROWS]
