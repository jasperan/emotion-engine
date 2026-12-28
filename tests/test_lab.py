"""The lab: change one person, record a run, count what happened, show it again."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys

import pytest
from click.testing import CliRunner

from emotionsim import cli as cli_module
from emotionsim.lab import cast, page, recording
from emotionsim.lab.layout import _crossings, place_positions
from emotionsim.lab.outcomes import outcomes, paired_difference, rows
from emotionsim.lab.runner import simulate
from emotionsim.scenarios.defaults import DEFAULT_SCENARIOS


@pytest.fixture(autouse=True)
def wide_terminal(monkeypatch):
    """What a command says must not depend on where the terminal of whoever runs the tests wraps it."""
    for console in (cli_module.console, cli_module.story):
        monkeypatch.setattr(console, "width", 200)


def names(scenario: dict) -> list[str]:
    return [p["name"] for p in cast.people(scenario)]


@pytest.fixture
def flood() -> dict:
    return cast.distinct_people(cast.builtin_scenario("Rising Flood"))


# ── cast ────────────────────────────────────────────────────────────────────

def test_repeated_people_appear_once_under_their_own_name(flood):
    assert len(names(flood)) == len(set(names(flood))) == 8
    assert not any("#" in n for n in names(flood))


def test_removing_a_person_changes_nothing_else(flood):
    changed, change = cast.remove_person(flood, "bobby")
    assert change == 'without Robert "Bobby" Williams'
    assert len(names(flood)) == 8  # the original is untouched
    assert set(names(flood)) - set(names(changed)) == {'Robert "Bobby" Williams'}
    assert changed["config"] == flood["config"]


def test_setting_a_trait_changes_that_trait_only(flood):
    changed, change = cast.set_trait(flood, "Victor.neuroticism=2")
    before = {p["name"]: p for p in cast.people(flood)}
    after = {p["name"]: p for p in cast.people(changed)}
    different = [(n, k) for n in before for k in before[n] if before[n][k] != after[n][k]]
    assert different == [("Victor Kozlov", "neuroticism")]
    assert "Victor Kozlov" in change and "2" in change


def test_a_change_the_model_cannot_read_is_refused(flood):
    """Dr. Chen's neuroticism is 3; 2 is the same sentence in the prompt, so it would test nothing."""
    with pytest.raises(cast.CastError, match="reads the same to the model"):
        cast.set_trait(flood, "Sarah.neuroticism=2")
    for trait in cast.TRAITS[:8]:  # every trait reaches the prompt at one end or the other
        person = cast.people(flood)[0]
        value = 1 if person[trait] >= 7 else 9
        assert cast.set_trait(flood, f"Sarah.{trait}={value}")[1]


@pytest.mark.parametrize("assignment", ["Victor", "Victor.neuroticism", "Victor.neuroticism=11", "Victor.neuroticism=x", "Victor.luck=3", "Nobody.neuroticism=3"])
def test_bad_changes_are_refused(flood, assignment):
    with pytest.raises(cast.CastError):
        cast.set_trait(flood, assignment)


# ── recording and outcomes ──────────────────────────────────────────────────

def _payload(step: int, where: dict[str, str], actions: list[dict], danger: list[str], health: float = 10) -> dict:
    return {
        "step": step,
        "world_state": {
            "hazard_level": 5,
            "locations": {n: {"hazard_affected": n in danger} for n in ("bridge", "street", "safe_hill")},
            "agents": {n: {"name": n, "role": "human", "location": at, "health": health, "stress_level": 5}
                       for n, at in where.items()},
        },
        "actions": actions,
        "messages": [],
    }


def _acts(who: str, at: str, helps: str | None = None) -> list[dict]:
    acted = [{"agent_name": who, "action_type": "cinematic", "parameters": {"action": f"{who} acts.", "speech": None, "location": at}}]
    return ([{"agent_name": who, "action_type": "help", "target": helps}] if helps else []) + acted


def _small() -> dict:
    persona = {**cast.people(cast.builtin_scenario("Rising Flood"))[0], "health": 10, "stress_level": 5}
    return {
        "name": "Small", "description": "",
        "config": {"initial_state": {"hazard_level": 5, "locations": {
            "bridge": {"nearby": ["street"], "hazard_affected": True},
            "street": {"nearby": ["bridge", "safe_hill"], "hazard_affected": True},
            "safe_hill": {"nearby": ["street"], "hazard_affected": False}}}},
        "agent_templates": [
            {"role": "human", "persona": {**persona, "name": n, "location": at}}
            for n, at in (("Ada", "bridge"), ("Bo", "bridge"), ("Cy", "safe_hill"))
        ],
    }


def test_leading_somebody_is_recorded_with_the_place_they_really_left():
    rec = recording.Recorder(_small())
    rec.add_step(_payload(
        1, {"Ada": "street", "Bo": "street", "Cy": "street"},
        _acts("Ada", "street", helps="Bo") + _acts("Bo", "street") + _acts("Cy", "street"), ["bridge", "street"],
    ))
    first, second, third = rec.finish()["steps"][0]["turns"]
    assert (first["from"], first["to"], first["helped"], first["led"]) == ("bridge", "street", "Bo", True)
    assert (second["from"], second["to"]) == ("street", "street")  # already there, brought by Ada
    assert not third["led"]


def test_somebody_who_already_moved_is_helped_but_not_led():
    rec = recording.Recorder(_small())
    rec.add_step(_payload(
        1, {"Ada": "safe_hill", "Bo": "street", "Cy": "street"},
        _acts("Bo", "street") + _acts("Cy", "street") + _acts("Cy", "street", helps="Bo"), ["bridge", "street"],
    ))
    assert [t["led"] for t in rec.finish()["steps"][0]["turns"]] == [False, False, False]


def test_outcomes_count_what_the_recording_shows():
    rec = recording.Recorder(_small())
    rec.add_step(_payload(
        1, {"Ada": "street", "Bo": "street", "Cy": "street"},
        _acts("Ada", "street", helps="Bo") + _acts("Cy", "street"), ["bridge", "street"],
    ))
    rec.add_step(_payload(2, {"Ada": "safe_hill", "Bo": "street", "Cy": "street"}, _acts("Ada", "safe_hill"), ["bridge", "street"], 0))
    result = outcomes(rec.finish())
    assert (result["out_of_danger_start"], result["out_of_danger_end"]) == (1, 1)
    assert result["in_danger_at_end"] == ["Bo", "Cy"]
    assert result["alone_at_end"] == ["Ada"]
    assert result["unresponsive"] == ["Ada", "Bo", "Cy"]
    assert result["help"] == [{"step": 1, "who": "Ada", "whom": "Bo", "led_from": "bridge", "led_to": "street"}]
    assert [e["who"] for e in result["went_into_danger"]] == ["Cy"]


def test_a_column_of_several_runs_shows_their_average():
    base = {"people": 8, "health_end": 6.0, "stress_end": 5.0, "help": [], "went_into_danger": [], "alone_at_end": []}
    table = dict(rows([[{**base, "out_of_danger_end": 4}, {**base, "out_of_danger_end": 7}]]))
    assert table["out of danger at the end"] == ["5.5 of 8"]


@pytest.mark.parametrize("content,reason", [
    ("nope", "not JSON"), ("[]", "not an EmotionSim recording"), ('{"format": "emotionsim.recording", "version": 99}', "version 99"),
])
def test_a_file_that_is_not_a_recording_is_refused(tmp_path, content, reason):
    path = tmp_path / "r.json"
    path.write_text(content)
    with pytest.raises(recording.RecordingError, match=reason):
        recording.load(path)


@pytest.mark.parametrize("name", list(DEFAULT_SCENARIOS))
def test_every_builtin_map_fits_and_stays_readable(name):
    places = cast.builtin_scenario(name)["config"]["initial_state"]["locations"]
    links = {n: p.get("nearby", []) for n, p in places.items()}
    positions = place_positions(links)
    assert set(positions) == set(places)
    assert all(0 <= v <= 1 for xy in positions.values() for v in xy)
    assert positions == place_positions(links)
    assert _crossings(positions, {frozenset((a, b)) for a in links for b in links[a] if b in links and a != b}) <= 1


# ── whole path ──────────────────────────────────────────────────────────────


def test_paired_difference_is_the_textbook_interval():
    # changes 1, 2, 3: mean 2, standard error 1/sqrt(3), t(2) = 4.30
    assert paired_difference([0, 0, 0], [1, 2, 3]) == pytest.approx((2, 2 - 4.30 / 3**0.5, 2 + 4.30 / 3**0.5))


@pytest.fixture
def stub(monkeypatch):
    from emotionsim.core.config import get_settings
    from emotionsim.llm.router import LLMRouter

    monkeypatch.setattr(get_settings(), "llm_backend", "stub")
    monkeypatch.setattr(get_settings(), "grounded_agents_enabled", False)
    monkeypatch.setattr(LLMRouter, "_instances", {}, raising=False)


@pytest.mark.asyncio
async def test_same_seed_gives_the_same_recording(stub, flood):
    first, second = await simulate(flood, 5, 3), await simulate(flood, 5, 3)
    for r in (first, second):
        r["run"].pop("seconds")
    assert first == second
    assert len(first["steps"]) == 3 and len(first["people"]) == 8


def test_page_is_self_contained_and_survives_markup_in_speech():
    rec = recording.Recorder(_small(), seed=1)
    acted = _acts("Ada", "bridge")
    acted[0]["parameters"]["speech"] = "</script><script>alert(1)</script>"
    rec.add_step(_payload(1, {"Ada": "bridge", "Bo": "bridge", "Cy": "safe_hill"}, acted, ["bridge"]))
    html = page.render(rec.finish())
    assert "alert(1)</script>" not in html
    assert "{{" not in html
    assert "src=" not in html and "@import" not in html
    data = json.loads(html.split('<script id="recording" type="application/json">')[1].split("</script>")[0])
    assert data["steps"][0]["turns"][0]["said"] == "</script><script>alert(1)</script>"


# ── command line ────────────────────────────────────────────────────────────

def test_demo_plays_the_bundled_run_without_model_or_database(tmp_path):
    done = subprocess.run(
        [sys.executable, "-m", "emotionsim.cli", "demo"], cwd=tmp_path, capture_output=True, text=True, timeout=120,
        env={"PATH": "", "LLM_BACKEND": "stub", "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(cli_module.Path(cli_module.__file__).parents[1])},
    )
    assert done.returncode == 0, done.stderr
    assert "how it ended" in done.stdout
    assert list(tmp_path.iterdir()) == []


def test_whatif_writes_both_runs_and_compares_them(stub, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    done = CliRunner().invoke(cli_module.cli, ["whatif", "--without", "Bobby", "--steps", "1", "--seeds", "2"])
    assert done.exit_code == 0, done.output
    folder = tmp_path / "runs" / "rising-flood-without-robert-bobby-williams"
    assert len(list(folder.glob("seed*.json"))) == 4
    assert json.loads((folder / "result.json").read_text())["seeds"] == [1, 2]
    kept = (folder / "seed1-as-written.json").read_bytes()
    CliRunner().invoke(cli_module.cli, ["whatif", "--without", "Bobby", "--steps", "2", "--seeds", "1"])
    assert (folder / "seed1-as-written.json").read_bytes() == kept and folder.with_name(folder.name + "-2").is_dir()
    assert "say nothing about behaviour" in done.output


@pytest.mark.parametrize("name", ["Bobby", "Sarah"])  # one starts in danger, the other does not
def test_removing_somebody_where_nobody_acts_changes_nothing(stub, tmp_path, name):
    """The missing person must not count on one side only."""
    args = ["whatif", "--without", name, "--steps", "2", "--seeds", "2", "--out", str(tmp_path)]
    output = CliRunner().invoke(cli_module.cli, args).output
    # Six rows; the seventh, people left alone, may really change when a neighbour is gone.
    assert output.count("+0, +0 to +0") >= 6, output


@pytest.mark.parametrize("args", [[], ["--without", "Bobby", "--set", "Victor.neuroticism=2"]])
def test_whatif_changes_exactly_one_thing(args):
    assert CliRunner().invoke(cli_module.cli, ["whatif", *args]).exit_code == 2


def test_run_then_replay(stub, tmp_path, monkeypatch):
    from emotionsim.core import database

    monkeypatch.chdir(tmp_path)
    for name in ("engine", "async_session_maker"):  # restored afterwards
        monkeypatch.setattr(database, name, getattr(database, name))
    monkeypatch.setattr(database, "configure_engine", _sqlite_here(database, tmp_path))
    ran = CliRunner().invoke(cli_module.cli, ["run", "-s", "rising", "-m", "2", "--seed", "1"])
    assert ran.exit_code == 0, ran.output
    assert "everybody will say the same line" in ran.output
    run_id = ran.output.split("Saved as run ")[1][:8]
    shown = CliRunner().invoke(cli_module.cli, ["replay", run_id])
    assert shown.exit_code == 0, shown.output
    assert "step 2" in shown.output and "how it ended" in shown.output


def _sqlite_here(database, folder):
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

    def configure() -> None:
        engine = create_async_engine(f"sqlite+aiosqlite:///{folder}/run.db")
        database.engine = engine
        database.async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    return configure


def test_whatif_takes_a_scenario_from_a_file(stub, tmp_path):
    mine = _small()
    mine["config"]["name"] = "Small town"
    mine["agent_templates"] = [{**t, "name": t["persona"]["name"]} for t in mine["agent_templates"]]
    path = tmp_path / "small.json"
    path.write_text(json.dumps(mine))
    args = ["whatif", "-s", str(path), "--without", "Ada", "--steps", "1", "--seeds", "1", "--out", str(tmp_path / "out")]
    done = CliRunner().invoke(cli_module.cli, args)
    assert done.exit_code == 0, done.output
    assert "Small, 3 people" in done.output
    assert (tmp_path / "out" / "small-without-ada" / "seed1-changed.json").exists()


def test_whatif_takes_a_saved_scenario_by_name_or_id(stub, tmp_path, monkeypatch):
    import asyncio

    from emotionsim.core import database
    from emotionsim.scenarios.library import scenario_row

    monkeypatch.chdir(tmp_path)
    for name in ("engine", "async_session_maker"):  # restored afterwards
        monkeypatch.setattr(database, name, getattr(database, name))
    monkeypatch.setattr(database, "configure_engine", _sqlite_here(database, tmp_path))

    async def save() -> str:
        async with cli_module.database() as db:
            row = scenario_row({**cast.builtin_scenario("Rising Flood"), "name": "Night Shift"})
            db.add(row)
            await db.commit()
            return row.id

    id_ = asyncio.run(save())
    for query in ("night", id_):
        found = asyncio.run(cli_module._scenario_to_change(query))
        assert (found["name"], len(cast.people(cast.distinct_people(found)))) == ("Night Shift", 8)
    missing = CliRunner().invoke(cli_module.cli, ["whatif", "-s", "Nope", "--without", "Bobby"])
    assert missing.exit_code == 1 and "No scenario matches 'Nope'" in missing.output


@pytest.mark.parametrize("change,reason", [
    (lambda s: s.pop("config"), "config: Field required"),
    (lambda s: s["agent_templates"][0].pop("persona"), "needs a persona"),
    (lambda s: s["agent_templates"][0]["persona"].update(name="Bo"), "two people called Bo"),
])
def test_a_file_that_is_not_a_scenario_is_refused(tmp_path, change, reason):
    scenario = _small()
    scenario["config"]["name"] = "w"
    scenario["agent_templates"] = [{**t, "name": t["persona"]["name"]} for t in scenario["agent_templates"]]
    change(scenario)
    (tmp_path / "s.json").write_text(json.dumps(scenario))
    with pytest.raises(cast.CastError, match=reason):
        cast.scenario_file(tmp_path / "s.json")


def test_different_people_with_one_name_are_not_merged():
    scenario = _small()
    for template, name in zip(scenario["agent_templates"], ("Guard #1", "Guard #2", "Guard #3")):
        template["persona"].update(name=name)
    scenario["agent_templates"][1]["persona"]["leadership"] = 1  # #1 and #3 differ in where they are
    assert names(cast.distinct_people(scenario)) == ["Guard", "Guard #2", "Guard #3"]


@pytest.mark.parametrize("args", [
    ["replay", str(cli_module.DEMO_RECORDING), "--html"],
    ["replay", str(cli_module.DEMO_RECORDING), "--json"],
    ["whatif", "--without", "Bobby", "--out"],
])
def test_an_unwritable_path_is_one_line(stub, tmp_path, args):
    (tmp_path / "file").write_text("not a folder")
    done = CliRunner().invoke(cli_module.cli, [*args, str(tmp_path / "file" / "below")])
    assert done.exit_code == 1 and isinstance(done.exception, SystemExit)
    assert "Cannot write" in done.output
    assert "seed 1" not in done.output  # said before the first run, not after it


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_people_on_a_page_can_be_told_apart():
    html = page.render(recording.load(cli_module.DEMO_RECORDING))
    code = html[html.index("const letters"):html.index("/* map */")]
    people = ["Dr. Sarah Chen #1", "Marcus Thompson #2", "Dr. Sarah Chen #9", 'Robert "Bobby" Williams #6', '"Doc"']
    script = f"const R = {{people: {json.dumps([{'name': n} for n in people])}}};\n{code}\nconsole.log(JSON.stringify(R.people.map(p => initials(p.name))))"
    shown = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True).stdout
    assert json.loads(shown) == ["SC1", "MT", "SC9", "RW", "D"]


def test_dev_names_the_port_the_dashboard_gets(tmp_path, monkeypatch):
    import socket

    from emotionsim.core import runtime

    started = []

    class Process:
        def __init__(self, command, **_):
            started.append(command)

        def poll(self):
            return 1

        terminate = kill = lambda self: None

        def wait(self, timeout=None):
            return 1

    (tmp_path / "frontend" / "node_modules").mkdir(parents=True)
    monkeypatch.setattr(runtime, "frontend_dir", lambda: tmp_path / "frontend")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(runtime, "collect_runtime_report", runtime.RuntimeReport)
    monkeypatch.setattr(subprocess, "Popen", Process)
    with socket.socket() as other:
        try:
            other.bind(("127.0.0.1", 5173))
            other.listen()
        except OSError:
            pass  # taken by something else, which does as well
        output = CliRunner().invoke(cli_module.cli, ["dev", "--port", "18999"]).output
    vite = started[1]
    port = vite[vite.index("--port") + 1]
    assert port != "5173" and "--strictPort" in vite
    assert f"http://localhost:{port}" in output


def test_unknown_scenario_is_a_message_and_a_failure(stub):
    done = CliRunner().invoke(cli_module.cli, ["eval", "--scenarios", "Nope"])
    assert done.exit_code == 1
    assert done.exception.__class__ is SystemExit
