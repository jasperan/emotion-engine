"""TokenLogger: one open handle per agent file, bounded, flushed per record."""
import json

import pytest

from emotionsim.llm.token_logger import TokenLogger


@pytest.fixture
def logger(tmp_path, monkeypatch):
    import emotionsim.llm.token_logger as module

    monkeypatch.setattr(module, "LOG_DIR", tmp_path)
    log = TokenLogger()
    yield log
    log.close()


async def test_records_are_appended_and_readable_while_open(logger, tmp_path):
    await logger.log_token("a1", "Ada", "Hel")
    await logger.log_token("a1", "Ada", "lo")
    await logger.log_done("a1", "Ada", 1, 2, 3.0)

    path = tmp_path / "agent_ada.jsonl"
    # The file is flushed per record so an external tailer sees it immediately.
    lines = [json.loads(line) for line in path.read_text().splitlines()]
    assert [r["event"] for r in lines] == ["token", "token", "done"]
    assert [r.get("t") for r in lines[:2]] == ["Hel", "lo"]


async def test_agent_files_are_kept_separate(logger, tmp_path):
    await logger.log_token("a1", "Ada", "x")
    await logger.log_token("a2", "Bob", "y")

    ada = (tmp_path / "agent_ada.jsonl").read_text()
    bob = (tmp_path / "agent_bob.jsonl").read_text()
    assert '"t": "x"' in ada and '"t": "y"' not in ada
    assert '"t": "y"' in bob and '"t": "x"' not in bob


async def test_open_handles_are_bounded(logger, tmp_path):
    logger._max_open_files = 4
    for i in range(20):
        await logger.log_token(f"a{i}", f"Agent {i}", "tok")
    assert len(logger._files) == 4
    assert (tmp_path / "agent_agent_0.jsonl").exists()
    assert (tmp_path / "agent_agent_19.jsonl").exists()


def test_open_handle_cap_stays_below_the_fd_limit(logger, monkeypatch):
    """A low RLIMIT_NOFILE shrinks the cache instead of exhausting fds."""
    import emotionsim.llm.token_logger as module

    monkeypatch.setattr(
        module.resource,
        "getrlimit",
        lambda _which: (100, 4096),
        raising=False,
    )
    capped = TokenLogger()
    try:
        assert capped._max_open_files == 36
    finally:
        capped.close()


async def test_reset_closes_handles_and_clears_files(logger, tmp_path):
    await logger.log_token("a1", "Ada", "x")
    assert logger._files
    logger.reset()
    assert not logger._files
    assert not (tmp_path / "agent_ada.jsonl").exists()


async def test_stats_still_aggregate(logger):
    await logger.log_done("a1", "Ada", 10, 20, 5.0)
    await logger.log_done("a1", "Ada", 1, 2, 1.0)
    stats = logger.get_stats()["a1"]
    assert stats["prompt_tokens"] == 11
    assert stats["completion_tokens"] == 22
    assert stats["call_count"] == 2
