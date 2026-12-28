"""Run logs: outside the package, one folder per run, and never a reason for a run to fail."""
from __future__ import annotations

import asyncio
import json
import logging
import sys
from pathlib import Path

import pytest

from emotionsim.core import run_logs
from emotionsim.core.config import get_settings
from emotionsim.core.run_logs import log_root, user_state_dir  # the real ones: conftest replaces log_root
from emotionsim.llm.pipeline_logger import log_pipeline_event
from emotionsim.llm.token_logger import TokenLogger


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(run_logs, "log_root", lambda: tmp_path / "logs")
    monkeypatch.setattr(run_logs, "_warned", set())
    return tmp_path / "logs"


@pytest.mark.skipif(sys.platform != "linux", reason="XDG directories")
def test_logs_go_to_the_state_directory_unless_a_folder_is_set(monkeypatch, tmp_path):
    monkeypatch.setattr(get_settings(), "run_log_dir", "")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    assert log_root() == tmp_path / "emotionsim" / "logs"
    monkeypatch.setenv("XDG_STATE_HOME", "relative/is/ignored")
    assert user_state_dir() == Path.home() / ".local" / "state" / "emotionsim"
    monkeypatch.setattr(get_settings(), "run_log_dir", str(tmp_path / "mine"))
    assert log_root() == tmp_path / "mine"


@pytest.mark.asyncio
async def test_runs_that_go_on_at_the_same_time_write_to_their_own_folders(root):
    tokens = TokenLogger()

    async def run(run_id: str) -> None:
        run_logs.open_run_log(run_id)
        for _ in range(3):
            await log_pipeline_event(run_id)
            await tokens.log_token("a", "Ada", run_id)
            await asyncio.sleep(0)

    await asyncio.gather(run("one"), run("two"))
    await asyncio.create_task(run("one"))  # going on later adds to what is there
    for run_id, lines in (("one", 6), ("two", 3)):
        for name in ("pipeline.log", "agent_ada.jsonl"):
            text = (root / run_id / name).read_text(encoding="utf-8")
            assert (text.count("\n"), text.count(run_id)) == (lines, lines)


@pytest.mark.asyncio
async def test_a_folder_that_cannot_be_written_is_one_warning(root, caplog):
    root.write_text("a file where the folder should be")
    with caplog.at_level(logging.WARNING):
        for run_id in ("one", "two"):
            run_logs.open_run_log(run_id)
            await log_pipeline_event("nothing happens")
    assert len(caplog.records) == 1 and "RUN_LOG_DIR" in caplog.text


@pytest.mark.asyncio
async def test_a_disk_that_fills_up_during_a_run_is_one_warning(root, caplog):
    run_logs.open_run_log("one")
    (root / "one" / "pipeline.log").mkdir()  # opening it for writing fails from now on
    with caplog.at_level(logging.WARNING):
        await log_pipeline_event("lost")
        await log_pipeline_event("lost")
    assert len(caplog.records) == 1


@pytest.mark.skipif(sys.platform == "win32", reason="the viewer needs termios")
@pytest.mark.asyncio
async def test_the_viewer_shows_the_newest_run_and_then_the_next(root):
    from emotionsim.tui.admin_viewer import AdminViewer

    async def run(run_id: str, who: str) -> None:
        run_logs.open_run_log(run_id)
        await log_pipeline_event("started")
        await TokenLogger().log_start("a", who, 1)

    await run("first", "Ada")
    viewer = AdminViewer()
    viewer._poll_tokens()
    assert (viewer.log_dir.name, list(viewer.panes)) == ("first", ["agent_ada"])
    await run("second", "Bo")
    viewer._last_token_poll = 0
    viewer._poll_tokens()
    assert (viewer.log_dir.name, list(viewer.panes)) == ("second", ["agent_bo"])


@pytest.mark.asyncio
async def test_a_run_with_many_people_keeps_few_files_open_and_loses_no_line(root, monkeypatch):
    monkeypatch.setattr(run_logs.RunLog, "MAX_OPEN_FILES", 4)
    run_logs.open_run_log("one")
    tokens = TokenLogger()
    for turn in ("Hel", "lo"):
        for person in range(10):
            await tokens.log_token(str(person), f"Person {person}", turn)
    assert len(run_logs._current.get()._files) == 4
    for person in range(10):  # readable while the run goes on
        text = (root / "one" / f"agent_person_{person}.jsonl").read_text(encoding="utf-8")
        assert [json.loads(line)["t"] for line in text.splitlines()] == ["Hel", "lo"]
