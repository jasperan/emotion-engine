"""Indexes on the per-run tables: declared in the models and added to existing DBs."""
import sqlite3

import pytest
from sqlalchemy import text

from emotionsim import models  # noqa: F401  (registers tables on Base.metadata)
from emotionsim.core import database

EXPECTED = {
    "ix_messages_run_step",
    "ix_messages_run_agent",
    "ix_steps_run_step",
    "ix_agents_run_id",
    "ix_conversations_run_id",
    "ix_runs_created_at",
    "ix_runs_scenario_id",
    "ix_runs_tenant_id",
}


async def _index_names(conn) -> set[str]:
    rows = await conn.execute(
        text("SELECT name FROM sqlite_master WHERE type='index'")
    )
    return {row[0] for row in rows}


async def test_init_db_creates_indexes_on_a_fresh_database(tmp_path, monkeypatch):
    url = f"sqlite+aiosqlite:///{tmp_path / 'fresh.db'}"
    monkeypatch.setattr(database, "_engine_url", None)
    database.configure_engine(url)
    await database.init_db()

    async with database.engine.connect() as conn:
        assert EXPECTED <= await _index_names(conn)


async def test_init_db_adds_missing_indexes_to_an_existing_database(tmp_path, monkeypatch):
    path = tmp_path / "legacy.db"
    # A database created before the indexes were declared: tables only.
    url = f"sqlite+aiosqlite:///{path}"
    monkeypatch.setattr(database, "_engine_url", None)
    database.configure_engine(url)
    await database.init_db()

    con = sqlite3.connect(path)
    for name in EXPECTED:
        con.execute(f"DROP INDEX {name}")
    con.commit()
    con.close()

    await database.init_db()

    con = sqlite3.connect(path)
    names = {row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='index'")}
    con.close()
    assert EXPECTED <= names


async def test_messages_and_steps_queries_use_the_run_indexes(tmp_path, monkeypatch):
    url = f"sqlite+aiosqlite:///{tmp_path / 'plan.db'}"
    monkeypatch.setattr(database, "_engine_url", None)
    database.configure_engine(url)
    await database.init_db()

    async with database.engine.connect() as conn:
        msg_plan = (
            await conn.execute(
                text(
                    "EXPLAIN QUERY PLAN SELECT * FROM messages "
                    "WHERE run_id = 'r' ORDER BY step_index, timestamp"
                )
            )
        ).fetchall()
        step_plan = (
            await conn.execute(
                text(
                    "EXPLAIN QUERY PLAN SELECT * FROM steps "
                    "WHERE run_id = 'r' ORDER BY step_index"
                )
            )
        ).fetchall()

    msg_detail = " ".join(str(row) for row in msg_plan)
    step_detail = " ".join(str(row) for row in step_plan)
    assert "ix_messages_run_step" in msg_detail
    assert "ix_steps_run_step" in step_detail
