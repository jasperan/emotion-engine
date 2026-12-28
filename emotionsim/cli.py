#!/usr/bin/env python3
"""EmotionSim command line."""
import asyncio
import itertools
import json
import random
import signal
import sys
from collections.abc import Coroutine, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, TypeVar

import click
import httpx
import questionary
from rich import box
from rich.console import Console
from rich.markup import escape
from rich.prompt import Confirm, Prompt
from rich.table import Table

from emotionsim import __version__
from emotionsim.core.config import get_settings
from emotionsim.lab.cast import CastError
from emotionsim.lab.recording import RecordingError
from emotionsim.schemas.run import MAX_SEED
from emotionsim.tui.renderer import PiStyleLogger
from emotionsim.tui.theme import PI_THEME

T = TypeVar("T")

console = Console(theme=PI_THEME, highlight=False)
#: For stories: long lines are hard to read on a wide terminal.
story = Console(theme=PI_THEME, highlight=False, width=min(console.width, 110))

#: The recorded run that ships with the package (see docs/recordings.md for how it was made).
DEMO_RECORDING = Path(__file__).parent / "lab" / "recordings" / "rising_flood.json"


def run_async(work: Coroutine[Any, Any, T]) -> T:
    """Run one command's async work, then close the model connections it opened."""
    async def main() -> T:
        try:
            return await work
        finally:
            from emotionsim.llm.router import LLMRouter

            await LLMRouter.close()

    return asyncio.run(main())


class Failure(click.ClickException):
    """An error the user can act on: printed without a traceback, exit code 1."""

    def show(self, file: Any = None) -> None:
        Console(stderr=True).print(f"[red]Error:[/red] {self.format_message()}", highlight=False)


@contextmanager
def writing(path: str | Path) -> Iterator[None]:
    """Say in one line that *path* cannot be written."""
    try:
        yield
    except OSError as exc:
        raise Failure(f"Cannot write {path}: {exc.strerror or exc}") from exc


# ============================================================================
# Shared by several commands
# ============================================================================

async def choose_model(agent_templates: list[dict[str, Any]]) -> dict[str, str]:
    """Settle which backend and model answer in runs of these agents, and say so.

    An explicitly configured backend is used as is. ``auto`` takes vLLM, then Ollama,
    then the offline stub. With Ollama, a model the scenario names is used when it is
    installed, and the configured one otherwise. Returns ``{"backend": ..., "model": ...}``.
    """
    from emotionsim.core.runtime import detect_llm_backend, list_ollama_models, pick_ollama_model
    from emotionsim.llm.router import backend_in_use
    from emotionsim.scenarios.library import models_named

    settings = get_settings()
    named = models_named(agent_templates)
    backend = await asyncio.to_thread(detect_llm_backend)
    if backend == "stub":
        console.print(
            "[yellow]No language model is running, so everybody will say the same line.[/yellow]\n"
            "[dim]That checks an installation. To see people behave: `emotionsim demo` plays a recorded run;\n"
            "for your own runs start Ollama and `ollama pull " + settings.ollama_default_model + "`.[/dim]\n"
        )
        return {"backend": "stub", "model": "offline stub"}
    if backend == "ollama":
        installed = await asyncio.to_thread(list_ollama_models, settings.ollama_base_url)
        wanted = settings.ollama_default_model
        if not installed:
            raise Failure(f"Ollama at {settings.ollama_base_url} has no models. Run: ollama pull {wanted}")

        def present(model: str) -> bool:
            return any(tag == model or tag.startswith(f"{model}:") for tag in installed)

        # The configured model only matters when the scenario's own are not all there.
        if not present(wanted) and not (named and all(present(m) for m in named)):
            if sys.stdin.isatty():
                console.print(f"[yellow]{wanted} is not installed in Ollama.[/yellow]")
                wanted = await questionary.select("Model to use", choices=installed).unsafe_ask_async()
            else:
                wanted = await asyncio.to_thread(pick_ollama_model, wanted, settings.ollama_base_url)
            settings.ollama_default_model = wanted
    used = await asyncio.to_thread(backend_in_use, named)
    console.print(f"[dim]Model: {used['model']} ({backend})[/dim]")
    return used


class database:
    """``async with database() as db``: a session on the detected database, tables created."""

    async def __aenter__(self):
        import emotionsim.models  # noqa: F401  (registers the tables init_db creates)
        from emotionsim.core import database as core

        await asyncio.to_thread(core.configure_engine)
        await core.init_db()
        self._engine = core.engine
        self._session = core.async_session_maker()
        return self._session

    async def __aexit__(self, *exc: Any) -> None:
        await self._session.close()
        await self._engine.dispose()


async def _all_scenarios(db: Any) -> list[tuple[str, Any]]:
    """Saved scenarios, generated files and built-ins not saved yet, as (source, item).

    The position in this list is the number `emotionsim scenarios` prints.
    """
    from sqlalchemy import select

    from emotionsim.models.scenario import Scenario
    from emotionsim.scenarios.defaults import DEFAULT_SCENARIOS
    from emotionsim.scenarios.library import rename_former_builtins
    from emotionsim.scenarios.storage import load_generated_scenarios

    await rename_former_builtins(db)
    found: list[tuple[str, Any]] = [
        ("saved", s) for s in (await db.execute(select(Scenario).order_by(Scenario.name))).scalars()
    ]
    names = {s.name for _, s in found}
    found += [("generated", g) for g in load_generated_scenarios() if g["name"] not in names]
    builtin = [create() for create in DEFAULT_SCENARIOS.values()]
    return found + [("built-in", b) for b in builtin if b.name not in names]


def _field(item: Any, name: str) -> Any:
    return item[name] if isinstance(item, dict) else getattr(item, name)


def _matching(scenarios: list[tuple[str, Any]], query: str) -> list[tuple[str, Any]]:
    """The scenarios a number, id or name means, or else those with *query* in their name."""
    wanted = query.strip().lower()
    exact = [
        (source, s) for source, s in scenarios
        if wanted == _field(s, "name").lower() or (source == "saved" and s.id == wanted)
    ]
    if exact:
        return exact
    if wanted.isdecimal() and int(wanted) < len(scenarios):
        return [scenarios[int(wanted)]]
    return [
        (source, s) for source, s in scenarios
        if wanted in _field(s, "name").lower() or (source == "generated" and wanted in s["filename"].lower())
    ]


def _several(query: str, matches: list[tuple[str, Any]]) -> Failure:
    """The error for a name that fits more than one scenario."""
    lines = "\n  ".join(
        f"{_field(s, 'name')} ({source}{', id ' + s.id if source == 'saved' else ''})" for source, s in matches
    )
    return Failure(f"Several scenarios match '{query}':\n  {lines}\nGive the whole name or the id.")


async def find_scenario(db: Any, query: str | None) -> Any:
    """Saved row for a number, id or part of a name. Saves a built-in or generated one first."""
    from emotionsim.scenarios.library import save_missing_builtins, scenario_row

    scenarios = await _all_scenarios(db)
    if query is None:
        if not sys.stdin.isatty():
            raise Failure("Say which scenario to run, e.g. --scenario \"Rising Flood\".")
        picked = await questionary.select(
            "Scenario", choices=[questionary.Choice(_field(s, "name"), value=i) for i, (_, s) in enumerate(scenarios)]
        ).unsafe_ask_async()
        matches = [scenarios[picked]]
    else:
        matches = _matching(scenarios, query)
    if not matches:
        names = "\n  ".join(_field(s, "name") for _, s in scenarios)
        raise Failure(f"No scenario matches '{query}'. There are:\n  {names}")
    if len(matches) > 1:
        raise _several(query or "", matches)
    source, item = matches[0]
    if source == "saved":
        return item
    if source == "built-in" and not any(where == "saved" for where, _ in scenarios):
        # A new database gets all of them, as from the server, which adds none to a used one.
        await save_missing_builtins(db)
        return next(s for where, s in await _all_scenarios(db) if where == "saved" and s.name == item.name)
    row = scenario_row(item)
    db.add(row)
    await db.commit()
    await db.refresh(row)
    return row


async def play_live(engine: Any, recorder: Any, simple: bool, verbose: bool) -> None:
    """Drive *engine* to the end while showing it; Ctrl-C stops after the current step."""
    from emotionsim.lab.playback import LiveView

    view = LiveView(story, recorder)
    logger = PiStyleLogger(console)
    logger._max_steps = engine.max_steps or 0

    def on_event(kind: str, data: dict[str, Any]) -> None:
        if not simple:
            view.handle(kind, data)
        else:
            if kind == "step_completed":
                recorder.add_step(data)
            if kind == "scene_turn":
                logger.log_scene_turn(data)
            elif kind == "scene_completed":
                logger.log_scene_end()
            elif kind != "message":  # already shown by the scene turn
                logger.log_event(kind, data)
        if verbose and kind == "step_completed":
            for t in engine.supervisor.get_all_telemetry().values():
                if t["tick_count"]:
                    console.print(
                        f"  [dim]{t['agent_name']:<28} {t['tick_count']} turns, "
                        f"{t['avg_tick_duration_ms'] / 1000:.1f}s on average, {t['status']}[/dim]"
                    )

    async def on_text(agent_id: str, text: str) -> None:
        agent = engine.agents.get(agent_id)
        name = agent.name if agent else agent_id
        if simple:
            logger.log_token(agent_id, text, name)
        else:
            view.thinking(name)

    engine.on_event = on_event
    interrupted = False

    def interrupt(signum: int, frame: Any) -> None:
        nonlocal interrupted
        if interrupted:
            raise KeyboardInterrupt
        interrupted = True
        console.print("[yellow]Stopping after this step. Ctrl-C again to stop now.[/yellow]")
        asyncio.get_running_loop().create_task(engine.stop())

    previous = signal.signal(signal.SIGINT, interrupt)
    try:
        with view:
            await engine.start(stream_callback=on_text)
    finally:
        signal.signal(signal.SIGINT, previous)

    telemetry = engine.supervisor.get_all_telemetry().values()
    failed = [t for t in telemetry if t["retry_count"]]
    if failed and not any(t["tick_count"] for t in telemetry):
        raise Failure(f"The model never answered: {failed[0]['last_error']}")
    if failed:
        console.print(
            f"[yellow]{sum(t['retry_count'] for t in failed)} turns failed "
            f"(last error: {failed[-1]['last_error']}); those people waited.[/yellow]"
        )


async def run_scenario(
    db: Any, scenario: Any, seed: int | None, max_steps: int | None, tick_delay: float | None,
    simple: bool, verbose: bool = False,
) -> None:
    """Create a run of *scenario*, show it live, print how it ended."""
    from emotionsim.lab.playback import header, show_outcome
    from emotionsim.lab.recording import Recorder
    from emotionsim.models.run import Run, RunStatus
    from emotionsim.scenarios.library import scenario_dict
    from emotionsim.simulation.engine import SimulationEngine

    used: dict[str, Any] = await choose_model(scenario.agent_templates)
    used["grounded"] = get_settings().grounded_agents_enabled is True
    steps = max_steps or scenario.config.get("max_steps") or get_settings().default_max_steps
    run = Run(scenario_id=scenario.id, seed=seed, max_steps=steps, status=RunStatus.PENDING)
    run.remember(**used, scenario=scenario_dict(scenario))
    db.add(run)
    await db.commit()
    await db.refresh(run)

    config = {**json.loads(json.dumps(scenario.config)), "max_steps": steps}
    if tick_delay is not None:
        config["tick_delay"] = tick_delay
    recorder = Recorder(scenario_dict(scenario), id=run.id, seed=seed, **used)
    engine = SimulationEngine(run_id=run.id, db_session=db)
    await engine.initialize({
        "config": config, "agent_templates": scenario.agent_templates, "seed": seed,
        "description": scenario.description,
    })
    header(story, recorder.finish())
    await play_live(engine, recorder, simple, verbose)
    show_outcome(story, recorder.finish())
    console.print(f"[dim]Saved as run {run.id[:8]}. See it again: emotionsim replay {run.id[:8]}  (add --html run.html for a page)[/dim]")


# ============================================================================
# Commands
# ============================================================================

@click.group(invoke_without_command=True, context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(version=__version__, prog_name="emotionsim")
@click.pass_context
def cli(ctx: click.Context) -> None:
    """Put a group of AI people in a disaster, watch who does what, change one thing, run it again.

    New here? `emotionsim demo` plays a recorded run. It needs no model and no database.
    """
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@cli.command()
@click.option("--pace", type=float, default=0.8, show_default=True, help="Seconds between turns (0 = print everything)")
def demo(pace: float) -> None:
    """Play a recorded run in the terminal. Needs no model, database or network."""
    _play_file(DEMO_RECORDING, pace)


@cli.command()
@click.argument("run")
@click.option("--html", type=click.Path(dir_okay=False, path_type=Path), help="Write one self-contained page instead")
@click.option("--json", "as_json", type=click.Path(dir_okay=False, path_type=Path), help="Write the recording as JSON instead")
@click.option("--pace", type=float, default=0.0, show_default=True, help="Seconds between turns")
def replay(run: str, html: Path | None, as_json: Path | None, pace: float) -> None:
    """Show a finished run again. RUN is a recording file or a run id (the first characters are enough)."""
    from emotionsim.lab import page, recording

    if Path(run).is_file():
        data = recording.load(run)
    elif run.endswith(".json"):
        raise Failure(f"There is no file {run}.")
    else:
        async def stored() -> dict[str, Any] | None:
            async with database() as db:
                return await recording.from_database(db, run)

        data = run_async(stored())
        if data is None:
            raise Failure(f"No run or recording called '{run}'. `emotionsim best` lists finished runs.")
    if not data["steps"]:
        raise Failure("That run has no finished steps.")
    if as_json:
        with writing(as_json):
            recording.save(data, as_json)
        console.print(f"Wrote {as_json}")
    if html:
        with writing(html):
            html.parent.mkdir(parents=True, exist_ok=True)
            html.write_text(page.render(data), encoding="utf-8")
        console.print(f"Wrote {html}")
    if not (html or as_json):
        _play(data, pace)


def _play_file(path: Path, pace: float) -> None:
    from emotionsim.lab import recording

    _play(recording.load(path), pace)


def _play(data: dict[str, Any], pace: float) -> None:
    from emotionsim.lab.playback import play

    try:
        play(story, data, pace if console.is_terminal else 0)
    except KeyboardInterrupt:
        console.print("\n[dim]Stopped.[/dim]")


@cli.command()
@click.option("--scenario", "-s", default="Rising Flood", show_default=True,
              help="Built-in scenario, a scenario in a JSON file, or the name or id of one you saved")
@click.option("--without", "without", metavar="NAME", help="Run it again without this person")
@click.option("--set", "assignment", metavar="NAME.TRAIT=VALUE", help='Run it again with one trait changed, e.g. "Victor.neuroticism=2"')
@click.option("--steps", "-m", type=click.IntRange(1, 100), default=8, show_default=True, help="Steps per run")
@click.option("--seeds", type=click.IntRange(1, 50), default=3, show_default=True, help="Pairs of runs")
@click.option("--seed", type=int, default=1, show_default=True, help="First seed")
@click.option("--out", type=click.Path(file_okay=False, path_type=Path), default=Path("runs"), show_default=True, help="Folder for the recordings")
def whatif(scenario: str, without: str | None, assignment: str | None, steps: int, seeds: int, seed: int, out: Path) -> None:
    """Change one thing and compare: every seed runs twice, once as written and once changed.

    \b
    emotionsim whatif --without Bobby
    emotionsim whatif --set "Victor.neuroticism=2" --seeds 5
    emotionsim whatif -s my-scenario.json --without Ada

    The name of a built-in scenario means the scenario as it ships. If you changed it in the
    dashboard, give the id of your version.
    """
    if (without is None) == (assignment is None):
        raise click.UsageError("Change exactly one thing: use --without NAME or --set NAME.TRAIT=VALUE.")
    run_async(_whatif(scenario, without, assignment, steps, range(seed, seed + seeds), out))


async def _scenario_to_change(query: str) -> dict[str, Any]:
    """A JSON file, a built-in by its whole name, or else what fits among built-in and saved ones."""
    from emotionsim.lab import cast
    from emotionsim.scenarios.defaults import DEFAULT_SCENARIOS
    from emotionsim.scenarios.library import scenario_dict

    if Path(query).is_file():
        return cast.scenario_file(query)
    if query.endswith(".json"):
        raise Failure(f"There is no file {query}.")
    wanted = query.strip().lower()
    if wanted in (name.lower() for name in DEFAULT_SCENARIOS):
        return cast.builtin_scenario(query)
    async with database() as db:
        matches = _matching(await _all_scenarios(db), query)
        names = {_field(s, "name") for _, s in matches}
        if len(names) == 1 and names <= set(DEFAULT_SCENARIOS) and wanted in min(names).lower():
            return cast.builtin_scenario(min(names))  # part of its name, so again as it ships
        if len(matches) > 1:
            raise _several(query, matches)
        if matches:
            found = scenario_dict(matches[0][1])
            return cast.checked_scenario(found, found["name"])
    raise Failure(
        f"No scenario matches '{query}'. Built in are:\n  " + "\n  ".join(DEFAULT_SCENARIOS)
        + "\n`emotionsim scenarios` also lists the ones you saved."
    )


async def _whatif(name: str, without: str | None, assignment: str | None, steps: int, seeds: range, out: Path) -> None:
    from emotionsim.lab import cast, recording
    from emotionsim.lab.outcomes import outcomes
    from emotionsim.lab.playback import show_pairs
    from emotionsim.lab.runner import RunFailed, simulate

    original = cast.distinct_people(await _scenario_to_change(name))
    changed, change = cast.remove_person(original, without) if without else cast.set_trait(original, assignment or "")
    with writing(out):  # find out before the runs, which can take an hour
        out = _new_folder(out, f"{_slug(original['name'])}-{_slug(change)}")
    console.print(f"[bold]{escape(original['name'])}[/bold], {len(cast.people(original))} people, {steps} steps. Changed: {escape(change)}")
    chosen = await choose_model(original["agent_templates"])

    both = {p["name"] for p in cast.people(original)} & {p["name"] for p in cast.people(changed)}
    failed = 0
    groups: dict[str, list[dict[str, Any]]] = {"as written": [], "changed": []}
    for seed in seeds:
        disaster: dict[tuple[int, str], Any] = {}  # the second run gets the disaster of the first
        for group, scenario in (("as written", original), ("changed", changed)):
            with console.status(f"seed {seed}, {group}") as status:
                def progress(kind: str, data: dict[str, Any], seed: int = seed, group: str = group) -> None:
                    if kind == "step_completed":
                        status.update(f"seed {seed}, {group}: step {data['step']} of {steps}")

                try:
                    data = await simulate(
                        scenario, seed, steps, change if group == "changed" else None, progress, disaster,
                    )
                except RunFailed as exc:
                    raise Failure(str(exc)) from exc
            failed += data["run"]["failed_turns"]
            path = out / f"seed{seed}-{_slug(group)}.json"
            with writing(path):
                recording.save(data, path)
            groups[group].append(outcomes(data, both))
            console.print(f"  seed {seed} {group:<11} [dim]{path}[/dim]")

    console.print(f"\nCounted over the {len(both)} people who are in both runs. Both runs of a pair have the same disaster.\n")
    show_pairs(console, seeds, groups["as written"], groups["changed"])
    if failed:
        turns = steps * len(seeds) * (len(cast.people(original)) + len(cast.people(changed)) + 1)
        console.print(f"[yellow]The model failed to answer {failed} of about {turns} times. Those people did nothing in that step, so do not trust the numbers.[/yellow]")
    with writing(out):
        (out / "result.json").write_text(json.dumps({
            "scenario": original["name"], "change": change, "steps": steps, "seeds": list(seeds),
            "backend": chosen["backend"], "model": chosen["model"], "failed_turns": failed,
            "counted": sorted(both), **{_slug(group): results for group, results in groups.items()},
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    console.print(f"[dim]{out}/result.json has every number.[/dim]")
    if chosen["backend"] == "stub":
        console.print("[yellow]These runs used the offline stub: nobody made a decision, so the numbers say nothing about behaviour.[/yellow]")


def _new_folder(parent: Path, name: str) -> Path:
    """A folder of its own for one experiment: an earlier one is evidence and stays as it is."""
    parent.mkdir(parents=True, exist_ok=True)
    for number in itertools.count(1):
        folder = parent / (name if number == 1 else f"{name}-{number}")
        try:
            folder.mkdir()
            return folder
        except FileExistsError:
            continue
    raise AssertionError


def _slug(text: str) -> str:
    return "-".join("".join(c if c.isalnum() else " " for c in text.lower()).split())


@cli.command()
@click.option("--scenario", "-s", default=None, help="Name (or part of it), number or id; asks when omitted")
@click.option("--max-steps", "-m", type=click.IntRange(1, 1000), default=None, help="Number of steps")
@click.option("--seed", type=click.IntRange(-MAX_SEED, MAX_SEED), default=None, metavar="INTEGER", help="Random seed")
@click.option("--tick-delay", "-d", type=float, default=None, help="Delay between steps (seconds)")
@click.option("--grounded/--no-grounded", default=None, help="People know only what they can perceive, and can help each other (default: GROUNDED_AGENTS_ENABLED)")
@click.option("--simple", is_flag=True, help="Stream the raw model output instead of the step view")
@click.option("--verbose", "-v", is_flag=True, help="Show turns, timing and status per person after each step")
@click.option("--force-vllm", is_flag=False, flag_value="http://localhost:8010", default=None, metavar="[URL]",
              help="Use vLLM, optionally at this URL")
def run(scenario: str | None, max_steps: int | None, seed: int | None, tick_delay: float | None,
        grounded: bool | None, simple: bool, verbose: bool, force_vllm: str | None) -> None:
    """Run one scenario and save it.

    \b
    emotionsim run --scenario "Rising Flood" --max-steps 10 --seed 42
    emotionsim run --force-vllm http://localhost:8020
    """
    settings = get_settings()
    if force_vllm:
        settings.llm_backend = "vllm"
        settings.vllm_base_url = force_vllm
    if grounded is not None:
        settings.grounded_agents_enabled = grounded

    async def go() -> None:
        async with database() as db:
            await run_scenario(db, await find_scenario(db, scenario), seed, max_steps, tick_delay, simple, verbose)

    run_async(go())


@cli.command()
@click.option("--scenarios", "-s", default=None,
              help="Comma-separated scenario names, or 'all' (default: first two built-ins)")
@click.option("--seeds", type=int, default=3, show_default=True, help="Seeds per scenario")
@click.option("--max-steps", "-m", type=int, default=10, show_default=True, help="Steps per run")
@click.option("--repeat", type=int, default=2, show_default=True, help="Runs per (scenario, seed) for the determinism check")
@click.option("--prompt-variants", default=None, help="Comma-separated prompt variants (default: just 'default')")
@click.option("--output", "-o", type=str, default=None, help="Write full results as JSON to this path")
@click.option("--json", "as_json", is_flag=True, help="Print results as JSON instead of a table")
def eval(scenarios: str | None, seeds: int, max_steps: int, repeat: int,
         prompt_variants: str | None, output: str | None, as_json: bool) -> None:
    """Check that the engine is deterministic: seeded runs on the offline stub, no network.

    Every (scenario, seed) runs --repeat times and the runs must be identical, step by
    step. Exits non-zero when they are not. It says nothing about how people behave.
    """
    import emotionsim.eval.harness as harness

    names = None
    if scenarios:
        known = harness.list_scenarios()
        names = known if scenarios.strip().lower() == "all" else [s.strip() for s in scenarios.split(",")]
        unknown = [n for n in names if n not in known]
        if unknown:
            raise Failure(f"Unknown scenario: {', '.join(unknown)}. Choose from: {', '.join(known)}")
    variants = [v.strip() for v in prompt_variants.split(",")] if prompt_variants else None
    result = run_async(harness.run_eval(
        scenario_names=names, seeds=seeds, max_steps=max_steps, repeat=repeat, prompt_variants=variants,
    ))

    if output:
        with writing(output):
            Path(output).write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
        Console(stderr=True).print(f"Results written to {output}")
    if as_json:
        click.echo(json.dumps(result, indent=2, default=str))
    else:
        table = Table(box=box.ROUNDED)
        for column in ("Scenario", "Seeds", "Runs", "Identical repeats"):
            table.add_column(column)
        broken = {v["scenario"] for v in result["determinism_violations"]}
        for name, stats in result["per_scenario"].items():
            table.add_row(name, str(seeds), str(stats["runs"]), "[red]no[/red]" if name in broken else "[green]yes[/green]")
        console.print(table)
    if not result["deterministic"]:
        raise Failure(f"{len(result['determinism_violations'])} seeds gave different runs.")


@cli.command()
@click.option("--url", "-u", default="ws://localhost:8000/api/ws", show_default=True, help="WebSocket base URL")
@click.option("--run-id", "-r", required=True, help="Run to watch")
@click.option("--simple", is_flag=True, help="Print raw events")
def monitor(url: str, run_id: str, simple: bool) -> None:
    """Watch a run that is going on in the server."""
    run_async(_monitor(url.rstrip("/"), run_id, simple))


async def _monitor(ws_base: str, run_id: str, simple: bool) -> None:
    import websockets

    from emotionsim.lab.playback import LiveView, header, show_outcome
    from emotionsim.lab.recording import Recorder

    api = ws_base.replace("ws", "http", 1).removesuffix("/ws")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            found = await client.get(f"{api}/runs/{run_id}")
            if found.status_code != 200:
                raise Failure(f"The server at {api} has no run {run_id} (HTTP {found.status_code}).")
            details = found.json()
            scenario = (await client.get(f"{api}/runs/{run_id}/scenario")).json()
    except httpx.HTTPError as exc:
        raise Failure(f"No EmotionSim server at {api}. Start one with: emotionsim dev") from exc

    recorder = Recorder(
        scenario, id=run_id, seed=details["seed"],
        backend=details["llm_backend"], model=details["model"], grounded=details["grounded"],
    )
    header(story, recorder.finish())
    if details["status"] in ("completed", "cancelled", "failed"):
        raise Failure(f"That run is already {details['status']}. Watch it with: emotionsim replay {run_id[:8]}")
    logger, view = PiStyleLogger(console), LiveView(story, recorder)
    try:
        async with websockets.connect(f"{ws_base}/{run_id}", max_size=None) as ws:
            with view:
                async for text in ws:
                    message = json.loads(text)
                    kind, data = message.get("event", ""), message.get("data") or {}
                    if simple:
                        if kind == "step_completed":
                            recorder.add_step(data)
                        logger.log_event(kind, data)
                    elif kind == "token":
                        view.thinking(data.get("agent_name", ""))
                    else:
                        view.handle(kind, data)
                    if kind in ("run_completed", "run_stopped"):
                        break
    except (OSError, websockets.WebSocketException) as exc:
        raise Failure(f"Lost the connection to {ws_base}: {exc}") from exc
    if recorder.finish()["steps"]:
        show_outcome(story, recorder.finish())


@cli.command()
@click.option("--create-builtin", is_flag=True, help="Save the built-in scenarios to the database")
def scenarios(create_builtin: bool) -> None:
    """List the scenarios you can run."""
    run_async(_list_scenarios(create_builtin))


async def _list_scenarios(create_builtin: bool) -> None:
    from emotionsim.scenarios.library import save_missing_builtins

    async with database() as db:
        if create_builtin:
            new = await save_missing_builtins(db)
            console.print(f"Saved {new} built-in scenarios." if new else "The built-in scenarios are already saved.")
        found = await _all_scenarios(db)

        table = Table(box=box.ROUNDED)
        table.add_column("#", style="dim", justify="right")
        table.add_column("Name", style="bold", no_wrap=True)
        table.add_column("People", justify="right")
        table.add_column("What happens")
        table.add_column("From", style="dim")
        for number, (source, item) in enumerate(found):
            templates = _field(item, "agent_templates") or []
            roles = [t["role"] if isinstance(t, dict) else t.role for t in templates]
            first_sentence = (_field(item, "description") or "").split(". ")[0].rstrip(".")
            table.add_row(str(number), escape(_field(item, "name")), str(roles.count("human")), escape(first_sentence), source)
        console.print(table)
        console.print('[dim]Run one: emotionsim run --scenario "<name or #>"[/dim]')


@cli.command()
def interactive() -> None:
    """Pick a scenario and its settings from a menu, then run it."""
    if not sys.stdin.isatty():
        raise Failure("The wizard needs a terminal. Use `emotionsim run --scenario ...` in scripts.")

    async def go() -> None:
        async with database() as db:
            scenario = await find_scenario(db, None)
            steps = click.prompt("Steps", type=click.IntRange(1, 1000), default=10)
            seed_text = Prompt.ask("Seed (blank for random)", default="")
            if seed_text and not seed_text.lstrip("-").isdigit():
                raise Failure(f"A seed is a whole number, got '{seed_text}'.")
            settings = get_settings()
            settings.grounded_agents_enabled = Confirm.ask(
                "Grounded people (they know only what they can perceive)?", default=True
            )
            await run_scenario(db, scenario, int(seed_text) if seed_text else None, steps, None, simple=False)

    run_async(go())


@cli.command()
@click.option("--url", "-u", default="http://localhost:8000", show_default=True, help="Server URL")
def status(url: str) -> None:
    """Check a running server and list its recent runs."""
    try:
        with httpx.Client(base_url=url, timeout=5.0) as client:
            health = client.get("/health")
            if health.status_code != 200 or "app" not in health.json():
                raise Failure(f"Something else is answering at {url} (HTTP {health.status_code} on /health). Is EmotionSim on another port?")
            runs = client.get("/api/runs/", params={"limit": 5}).json()
    except (httpx.HTTPError, ValueError) as exc:
        raise Failure(f"No EmotionSim server at {url}. Start one with: emotionsim dev") from exc
    console.print(f"[green]Healthy[/green]  {health.json()['app']} at {url}")
    if not runs:
        console.print("[dim]No runs yet.[/dim]")
        return
    table = Table(box=box.SIMPLE)
    for column in ("Run", "Status", "Steps"):
        table.add_column(column)
    for item in runs:
        table.add_row(item["id"][:8], item["status"], f"{item['current_step']}/{item['max_steps']}")
    console.print(table)


# ============================================================================
# Doctor Command (environment health report)
# ============================================================================

@cli.command()
def doctor():
    """Report environment health: LLM backends, database, GPU, embeddings.

    Runs the same auto-detection the stack uses at startup, so what you see
    here is exactly what `emotionsim run` / `emotionsim dev` will use.
    """
    from emotionsim.core.runtime import collect_runtime_report

    report = collect_runtime_report()

    console.print("\n[bold cyan]EmotionSim Doctor[/bold cyan]")
    console.print("Environment health report\n")

    def row(ok: bool, label: str, detail: str = "") -> None:
        icon = "[green]✓[/green]" if ok else "[red]✗[/red]"
        suffix = f" [dim]({detail})[/dim]" if detail else ""
        console.print(f"  {icon} {label}{suffix}")

    console.print("[bold]LLM Backend[/bold]")
    console.print(f"  configured: [white]{report.llm_backend}[/white]")
    if report.vllm_reachable:
        row(True, "vLLM", report.vllm_url)
    else:
        row(False, f"vLLM ({report.vllm_url})", "not reachable — parallel scene mode unavailable")
    if report.ollama_reachable:
        row(True, f"Ollama ({report.ollama_url})")
        if report.ollama_models:
            console.print(f"    models: [dim]{', '.join(report.ollama_models[:8])}[/dim]")
        if report.ollama_chosen_model:
            console.print(f"    will use: [green]{report.ollama_chosen_model}[/green]")
        if not report.ollama_uses_gpu:
            console.print(
                "  [red]✗[/red] models running on [bold]CPU[/bold] (size_vram=0) — "
                "ticks will take minutes each."
            )
            console.print(
                "    Fix: check Ollama's GPU setup (container GPU exposure / OLLAMA_LLAMALIB), "
                "or set LLM_BACKEND=stub for fast deterministic iteration."
            )
    else:
        row(False, f"Ollama ({report.ollama_url})", "not reachable")
    if not report.vllm_reachable and not report.ollama_reachable:
        console.print(
            "  [yellow]![/yellow] No live LLM; the offline [white]stub[/white] backend will be used. "
            "Sims run deterministically without inference."
        )

    console.print("\n[bold]Hardware[/bold]")
    if report.gpu_present:
        row(True, "GPU", report.gpu_name)
    else:
        row(False, "GPU (nvidia-smi)", "none detected — CPU inference only")

    console.print("\n[bold]Database[/bold]")
    if report.oracle_reachable:
        row(True, "Oracle DB", report.oracle_url)
    else:
        row(False, f"Oracle ({report.oracle_db_host}:{report.oracle_db_port})", "unreachable — SQLite fallback will be used")
        console.print(f"    fallback: [green]sqlite+aiosqlite:///{report.sqlite_path}[/green]")

    console.print("\n[bold]Extras[/bold]")
    if report.embedder_present:
        row(True, "Embeddings (nomic-embed-text)")
    else:
        row(False, "Embeddings (nomic-embed-text)", "not in Ollama — graph memory degrades to keyword-only")
    row(report.frontend_ready, "Frontend (frontend/node_modules)", "npm install needed" if not report.frontend_ready else "ready")

    console.print("\n[bold]Effective runtime[/bold]")
    console.print(
        f"  LLM: [green]{report.effective_llm_backend}[/green]  |  "
        f"DB: [green]{report.database_backend}[/green]  |  "
        f"Parallel scenes: [green]{'yes' if report.vllm_reachable else 'no (sequential)'}[/green]"
    )
    console.print()


# ============================================================================
# Dev Command (one-shot local dev stack)
# ============================================================================

@cli.command()
@click.option("--no-frontend", is_flag=True, help="Skip starting the SvelteKit frontend")
@click.option("--port", "-p", default=8000, help="Backend port")
@click.option("--reload", is_flag=True, help="Auto-reload the backend on code changes")
def dev(no_frontend: bool, port: int, reload: bool):
    """Start the full local stack with auto-detected services (one command).

    Detects LLM backend (vLLM → Ollama → stub) and database (Oracle →
    SQLite), then starts the FastAPI backend — and the SvelteKit frontend
    when available. Ctrl-C stops everything.
    """
    import os
    import socket
    import subprocess
    import time

    from emotionsim.core.runtime import collect_runtime_report, frontend_dir

    report = collect_runtime_report()
    console.print(f"\n[bold cyan]EmotionSim dev[/bold cyan]")
    console.print(
        f"  LLM: [green]{report.effective_llm_backend}[/green]  |  "
        f"DB: [green]{report.database_backend}[/green]"
    )
    if report.effective_llm_backend == "stub":
        console.print(
            "  [yellow]![/yellow] No LLM reachable — simulations use the deterministic stub. "
            "Start Ollama/vLLM for real inference."
        )

    def in_use(port: int) -> bool:
        for family, address in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
            try:
                with socket.socket(family) as probe:
                    if probe.connect_ex((address, port)) == 0:
                        return True
            except OSError:  # no IPv6 here
                pass
        return False

    host = os.environ.get("API_HOST", "127.0.0.1")
    if in_use(port):
        raise Failure(f"Port {port} is in use. Choose another: emotionsim dev --port {port + 1}")

    env = os.environ.copy()
    env.setdefault("LLM_BACKEND", "auto")
    if report.ollama_reachable and report.ollama_chosen_model:
        env.setdefault("OLLAMA_DEFAULT_MODEL", report.ollama_chosen_model)

    backend_cmd = [sys.executable, "-m", "uvicorn", "emotionsim.main:app", "--host",
                   host, "--port", str(port)]
    if reload:
        backend_cmd.append("--reload")

    procs: list[subprocess.Popen] = []
    try:
        console.print(f"[bold]Starting backend[/bold] on http://localhost:{port}")
        procs.append(subprocess.Popen(backend_cmd, env=env))

        frontend = None if no_frontend else frontend_dir()
        if frontend and (frontend / "node_modules").is_dir():
            web_port = next((p for p in range(5173, 5273) if p != port and not in_use(p)), None)
            if web_port is None:
                raise Failure("Ports 5173 to 5272 are all in use, so the dashboard cannot start. Use --no-frontend.")
            console.print(f"[bold]Starting frontend[/bold] on http://localhost:{web_port}")
            procs.append(
                subprocess.Popen(
                    # Plain "dev" would start a second backend. Without --strictPort Vite would
                    # move to another port than the one printed here.
                    ["npm", "run", "dev:frontend", "--", "--port", str(web_port), "--strictPort"],
                    cwd=frontend,
                    env={**env, "VITE_API_PROXY": f"http://127.0.0.1:{port}"},
                )
            )
        elif frontend:
            console.print(f"[yellow]![/yellow] No dashboard: run [white]npm install[/white] in {frontend} first.")
        elif not no_frontend:
            console.print("[yellow]![/yellow] No dashboard: it is only in a clone of the repository, not in the installed package.")

        console.print("\nPress Ctrl-C to stop everything.\n")
        while all(p.poll() is None for p in procs):
            time.sleep(0.5)
        raise Failure("The server or the dashboard stopped; its message is above.")
    except KeyboardInterrupt:
        console.print("\n[yellow]Stopping...[/yellow]")
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()
        console.print("[green]Stopped.[/green]")


@cli.command()
@click.option("--limit", "-n", default=10, show_default=True, help="Number of runs to show")
def best(limit: int) -> None:
    """Finished runs, ranked by average health minus average stress."""
    run_async(_best(limit))


async def _best(limit: int) -> None:
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload

    from emotionsim.models.run import Run, RunStatus

    async with database() as db:
        runs = (await db.execute(
            select(Run).where(Run.status == RunStatus.COMPLETED).options(selectinload(Run.scenario))
        )).scalars().all()
    # Runs stored without these metrics cannot be ranked: leave them out, do not guess.
    ranked = sorted(
        ((r.metrics["avg_health"] - r.metrics["avg_stress"], r) for r in runs
         if r.metrics and "avg_health" in r.metrics and "avg_stress" in r.metrics),
        key=lambda pair: pair[0], reverse=True,
    )
    if not ranked:
        console.print("No finished runs yet. Make one: emotionsim run --scenario \"Rising Flood\" --max-steps 10")
        return
    table = Table(box=box.ROUNDED)
    for column in ("Run", "Scenario", "Seed", "Steps", "Health", "Stress", "Health - stress"):
        table.add_column(column)
    for score, item in ranked[:limit]:
        table.add_row(
            item.id[:8], item.scenario_name or item.scenario.name, str(item.seed), str(item.current_step),
            f"{item.metrics['avg_health']:.1f}", f"{item.metrics['avg_stress']:.1f}", f"{score:+.1f}",
        )
    console.print(table)
    console.print("[dim]See one again: emotionsim replay <run>[/dim]")


@cli.command()
@click.option("--count", "-n", default=None, type=click.IntRange(min=1), help="Number of runs (default: until Ctrl-C)")
@click.option("--scenario", "-s", default=None, help="Always this scenario (default: a random built-in each time)")
@click.option("--max-steps", "-m", type=click.IntRange(1, 1000), default=None, help="Steps per run")
def auto(count: int | None, scenario: str | None, max_steps: int | None) -> None:
    """Run simulations one after another."""
    from emotionsim.scenarios.defaults import DEFAULT_SCENARIOS

    async def go() -> None:
        done = 0
        while count is None or done < count:
            async with database() as db:
                row = await find_scenario(db, scenario or random.choice(list(DEFAULT_SCENARIOS)))
                await run_scenario(db, row, random.randint(1, 10000), max_steps, None, simple=False)
            done += 1

    try:
        run_async(go())
    except KeyboardInterrupt:
        console.print("\n[dim]Stopped.[/dim]")


# ============================================================================
# Viewer Command: Real-time admin dashboard (ORBR-style)
# ============================================================================

@cli.command()
@click.option("--log-dir", "-l", default=None, help="Log folder of one run (default: the newest run, see RUN_LOG_DIR)")
@click.option("--max-agents", "-n", default=10, type=int, help="Max agent panes to display")
def viewer(log_dir: str | None, max_agents: int):
    """Launch the real-time admin dashboard (ORBR-style token viewer)."""
    from emotionsim.tui.admin_viewer import AdminViewer

    v = AdminViewer(log_dir=log_dir, max_agents=max_agents)
    console.print(f"[cyan]Launching admin viewer...[/cyan]  log_dir={v.log_dir}")
    console.print("[dim]Press q to quit, f to toggle follow mode[/dim]\n")
    try:
        v.run()
    except KeyboardInterrupt:
        console.print("\n[dim]Viewer stopped.[/dim]")


def main() -> None:
    """Entry point: user errors become one line, not a traceback."""
    try:
        cli(standalone_mode=False)
    except click.exceptions.Exit as exc:
        sys.exit(exc.exit_code)
    except (click.Abort, KeyboardInterrupt):
        console.print("\n[dim]Stopped.[/dim]")
        sys.exit(130)
    except click.ClickException as exc:
        exc.show()
        sys.exit(exc.exit_code)
    except (CastError, RecordingError) as exc:
        Failure(str(exc)).show()
        sys.exit(1)


if __name__ == "__main__":
    main()
