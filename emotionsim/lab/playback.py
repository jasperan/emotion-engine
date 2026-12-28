"""A recording in the terminal: what happened, step by step, and how it ended."""
from __future__ import annotations

import time
from collections.abc import Sequence
from typing import Any

from rich.console import Console
from rich.markup import escape
from rich.padding import Padding
from rich.table import Table

from emotionsim.lab.outcomes import ROWS, differences, outcomes, rows

PLACE, DANGER, SAFE, PERSON, QUIET = "bold", "#e07a5f", "#8fb39a", "bold #dfae87", "grey58"


def label(name: str) -> str:
    return name.replace("_", " ")


def play(console: Console, recording: dict[str, Any], pace: float = 0.0) -> None:
    """Print the whole run. *pace* is the pause after each thing said or done, in seconds."""
    header(console, recording)
    danger = {p["name"] for p in recording["places"] if p["danger"]}
    show_places(console, recording, {p["name"]: p["starts_at"] for p in recording["people"]}, danger)
    for step in recording["steps"]:
        show_step(console, recording, step, pace)
    show_outcome(console, recording)


def header(console: Console, recording: dict[str, Any]) -> None:
    run = recording["run"]
    about = [f"{len(recording['people'])} people", f"seed {run.get('seed')}"]
    if run.get("model"):
        about.append(str(run["model"]))
    console.print(f"\n[bold]{escape(run['scenario'])}[/bold]  [{QUIET}]{escape(' · '.join(about))}[/{QUIET}]")
    if run.get("change"):
        console.print(f"Changed: {escape(run['change'])}")
    if run.get("backend") == "stub":
        console.print(
            f"[{DANGER}]No model was used: everybody says the same line. "
            f"This checks the machinery, not behaviour.[/{DANGER}]"
        )


def show_places(
    console: Console, recording: dict[str, Any], where: dict[str, str], danger: set[str],
    states: dict[str, Any] | None = None,
) -> None:
    """One line per occupied place."""
    table = Table(box=None, show_header=False, padding=(0, 2, 0, 0))
    table.add_column(no_wrap=True)
    table.add_column()
    for place in recording["places"]:
        here = [name for name, at in where.items() if at == place["name"]]
        if not here:
            continue
        colour = DANGER if place["name"] in danger else SAFE
        names = []
        for name in here:
            note = ""
            if states:
                state = states[name]
                if state["health"] <= 0:
                    note = f" [{DANGER}]unresponsive[/{DANGER}]"
                elif state["health"] <= 4:
                    note = f" [{DANGER}]health {state['health']:.0f}[/{DANGER}]"
                elif state["stress"] >= 8:
                    note = f" [{QUIET}]stress {state['stress']:.0f}[/{QUIET}]"
            names.append(f"{escape(name)}{note}")
        table.add_row(f"[{colour}]■[/{colour}] [{PLACE}]{label(place['name'])}[/{PLACE}]", ", ".join(names))
    console.print(Padding(table, (0, 0, 0, 2)))


def show_step(console: Console, recording: dict[str, Any], step: dict[str, Any], pace: float = 0.0) -> None:
    hazard = float(step["hazard"])
    console.rule(
        f"[bold]step {step['step']}[/bold]  [{DANGER}]{'▮' * round(hazard)}[/{DANGER}]"
        f"[{QUIET}]{'▯' * (10 - round(hazard))} hazard {hazard:g}[/{QUIET}]",
        style=QUIET, align="left",
    )
    if step["narration"]:
        console.print(Padding(f"[italic]{escape(step['narration'])}[/italic]", (0, 2)))
        time.sleep(pace)
    for turn in step["turns"]:
        felt = f", {turn['felt']}" if turn["felt"] else ""
        console.print(f"\n  [{PERSON}]{escape(turn['who'])}[/{PERSON}] [{QUIET}]at the {escape(label(turn['from'] or '?') + felt)}[/{QUIET}]")
        if turn["did"]:
            console.print(Padding(escape(turn["did"]), (0, 2, 0, 4)))
        if turn["said"]:
            console.print(Padding(f"[bold]“{escape(turn['said'])}”[/bold]", (0, 2, 0, 4)))
        notes = []
        if turn["helped"]:
            notes.append(f"{'leads' if turn['led'] else 'helps'} {turn['helped']}")
        if turn["led"]:
            notes[-1] += f" to the {label(turn['to'])}"
        elif turn["from"] != turn["to"]:
            notes.append(f"goes to the {label(turn['to'])}")
        if notes:
            console.print(Padding(f"[{SAFE}]→ {escape(', '.join(notes))}[/{SAFE}]", (0, 2, 0, 4)))
        time.sleep(pace)
    console.print()
    show_places(
        console, recording, {n: s["at"] for n, s in step["people"].items()}, set(step["danger"]), step["people"]
    )


def show_outcome(console: Console, recording: dict[str, Any]) -> None:
    result = outcomes(recording)
    console.rule("[bold]how it ended[/bold]", style=QUIET, align="left")
    show_outcomes(console, result)
    for entry in result["help"]:
        led = f", and led them from the {label(entry['led_from'])} to the {label(entry['led_to'])}" if entry["led_to"] else ""
        console.print(f"  [{QUIET}]step {entry['step']}[/{QUIET}] {escape(entry['who'])} helped {escape(entry['whom'])}{led}")
    console.print()


def show_outcomes(console: Console, result: dict[str, Any]) -> None:
    table = Table(box=None, padding=(0, 2, 0, 2), show_header=False)
    for name, (value,) in rows([[result]]):
        table.add_row(name, f"[bold]{value}[/bold]")
    console.print(table)


def show_pairs(console: Console, seeds: Sequence[int], before: list[dict[str, Any]], after: list[dict[str, Any]]) -> None:
    """Pairs of runs that differ in one thing: each pair, then the average, then what it allows to say."""
    table = Table(box=None, padding=(0, 2, 0, 2))
    table.add_column("out of danger at the end")
    for column in ("as written", "changed"):
        table.add_column(column, justify="right")
    for seed, a, b in zip(seeds, before, after, strict=True):
        table.add_row(f"seed {seed}", *(f"[bold]{o['out_of_danger_end']} of {o['people']}[/bold]" for o in (a, b)))
    console.print(table)
    console.print()

    several = len(before) > 1
    table = Table(box=None, padding=(0, 2, 0, 2))
    table.add_column(f"average of {len(before)} seeds" if several else "")
    for column in ("as written", "changed"):
        table.add_column(column, justify="right")
    if several:
        table.add_column("difference, 95% interval")
    spread = differences(before, after) if several else [None] * len(ROWS)
    for (name, values), change in zip(rows([before, after]), spread):
        cells = [f"[bold]{v}[/bold]" for v in values]
        if change:
            middle, low, high = (round(v, 1) + 0.0 for v in change)
            cells.append(f"{middle:+g}, {low:+g} to {high:+g}")
        table.add_row(name, *cells)
    console.print(table)
    console.print()

    if not several:
        console.print(f"[{QUIET}]One pair shows what can happen, not what usually happens. Use more --seeds.[/{QUIET}]")
        return
    middle, low, high = spread[0]
    if low <= 0 <= high:
        console.print(f"These {len(before)} pairs cannot tell whether the change keeps more or fewer people out of danger.")
    else:
        console.print(f"In these {len(before)} pairs the change leaves {'more' if middle > 0 else 'fewer'} people out of danger.")
    console.print(
        f"[{QUIET}]That is the outcome to judge by. The other rows help to explain it; with this many of them, "
        f"one is likely to look clear by chance.[/{QUIET}]"
    )


class LiveView:
    """Shows a run that is still going: a status line while people decide, then each step."""

    def __init__(self, console: Console, recorder: Any) -> None:
        self.console, self.recorder = console, recorder
        self._step, self._who = 1, ""
        self._status = console.status("")

    def __enter__(self) -> "LiveView":
        self._status.start()
        self._update()
        return self

    def __exit__(self, *exc: Any) -> None:
        self._status.stop()

    def thinking(self, name: str) -> None:
        if name != self._who:
            self._who = name
            self._update()

    def handle(self, kind: str, data: dict[str, Any]) -> None:
        if kind == "step_completed":
            self.recorder.add_step(data)
            recording = self.recorder.finish()
            show_step(self.console, recording, recording["steps"][-1])
            self._step, self._who = data["step"] + 1, ""
            self._update()
        elif kind == "agent_error":
            self.console.print(f"  [{DANGER}]{escape(str(data.get('agent_name', 'Somebody')))}: {escape(str(data.get('error')))}[/{DANGER}]")

    def _update(self) -> None:
        self._status.update(f"[{QUIET}]step {self._step}: {escape(self._who) + ' decides' if self._who else 'the situation changes'}[/{QUIET}]")
