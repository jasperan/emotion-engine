"""Memory recall: cached embeddings and column-projected reads stay exact."""
import pytest
from sqlalchemy import event

from emotionsim.models.graph import MemoryNodeModel
from emotionsim.storage.oracle_graph_storage import OracleGraphStorage


def _vec(i: int) -> list[float]:
    return [((i * 7 + j) % 13) / 13.0 for j in range(8)]


async def _seed(session, n: int = 30) -> None:
    session.add_all(
        [
            MemoryNodeModel(
                run_id="run",
                agent_id="agent",
                memory_type="observation",
                content=f"memory {i} water rising at the bridge",
                importance=5,
                emotional_valence=0.0,
                step_number=i,
                embedding_json=_vec(i),
            )
            for i in range(n)
        ]
    )
    await session.commit()


@pytest.mark.asyncio
async def test_recall_scores_match_the_direct_cosine_formula(db_session):
    await _seed(db_session)
    storage = OracleGraphStorage(db_session)
    query_vec = _vec(3)

    results = await storage.search_memories("run", "agent", "water", 5, query_vec)

    assert len(results) == 5
    # Best match must be the memory whose embedding equals the query vector.
    assert results[0]["content"].startswith("memory 3 ")
    assert results[0]["relevance_score"] >= results[1]["relevance_score"]
    # The top score must be the cosine of _vec(3) against itself: 1.0 for the
    # vector term alone, plus the keyword term for "water".
    assert results[0]["relevance_score"] == pytest.approx(0.7 * 1.0 + 0.3 * 1.0)


@pytest.mark.asyncio
async def test_second_recall_reuses_cached_embeddings(db_session):
    await _seed(db_session)
    storage = OracleGraphStorage(db_session)

    await storage.search_memories("run", "agent", "water", 5, _vec(3))
    cached = len(storage._embedding_cache)
    assert cached == 30

    # Second recall over the same rows must not re-read the embedding column.
    selects: list[str] = []

    def _capture(conn, cursor, statement, parameters, context, executemany):
        selects.append(statement)

    bind = db_session.get_bind()
    engine = getattr(bind, "sync_engine", bind)
    event.listen(engine, "before_cursor_execute", _capture)
    try:
        again = await storage.search_memories("run", "agent", "water", 5, _vec(3))
    finally:
        event.remove(engine, "before_cursor_execute", _capture)

    assert again and all("embedding_json" not in s for s in selects)


@pytest.mark.asyncio
async def test_new_memory_is_picked_up_after_it_is_added(db_session):
    storage = OracleGraphStorage(db_session)
    await storage.add_memory(
        run_id="run", agent_id="agent", content="first", memory_type="observation",
        importance=5, emotional_valence=0.0, step_number=1, embedding=_vec(1),
    )
    first = await storage.search_memories("run", "agent", "first", 5, _vec(1))
    assert first and first[0]["content"] == "first"

    await storage.add_memory(
        run_id="run", agent_id="agent", content="second bridge", memory_type="observation",
        importance=5, emotional_valence=0.0, step_number=2, embedding=_vec(1),
    )
    second = await storage.search_memories("run", "agent", "bridge", 5, _vec(1))
    assert "second bridge" in [r["content"] for r in second]


@pytest.mark.asyncio
async def test_keyword_only_recall_without_query_embedding(db_session):
    await _seed(db_session, n=5)
    storage = OracleGraphStorage(db_session)
    results = await storage.search_memories("run", "agent", "bridge", 3, None)
    assert len(results) == 3
    assert all(r["relevance_score"] > 0 for r in results)


@pytest.mark.asyncio
async def test_mismatched_embedding_length_scores_zero_vector(db_session):
    db_session.add(
        MemoryNodeModel(
            run_id="run", agent_id="agent", memory_type="observation",
            content="odd", importance=5, emotional_valence=0.0, step_number=1,
            embedding_json=[1.0, 2.0, 3.0],
        )
    )
    await db_session.commit()
    storage = OracleGraphStorage(db_session)
    results = await storage.search_memories("run", "agent", "nomatch", 5, [1.0, 2.0])
    assert results[0]["relevance_score"] == 0.0
