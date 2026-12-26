"""Engine invariants: termination guarantees and transient world-state keys."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from emotionsim.simulation.engine import SimulationEngine, SimulationState
from emotionsim.simulation.scene_director import SceneDirector
from emotionsim.simulation.scene_processor import SceneProcessor


def _human(name: str, extraversion: int = 5) -> SimpleNamespace:
    return SimpleNamespace(name=name, role="human", persona=SimpleNamespace(extraversion=extraversion))


def _running_engine(db_session, **kwargs) -> SimulationEngine:
    engine = SimulationEngine(run_id="invariants", db_session=db_session)
    engine.state = SimulationState.RUNNING
    engine._complete_run = AsyncMock()
    for key, value in kwargs.items():
        setattr(engine, key, value)
    return engine


def _count_steps(engine: SimulationEngine) -> list[int]:
    executed: list[int] = []

    async def fake_step(stream_callback=None):
        assert len(executed) < 50, "loop kept stepping past every cap"
        engine.current_step += 1
        executed.append(engine.current_step)

    engine._execute_step = fake_step
    return executed


class TestTermination:
    def test_documented_safety_cap(self):
        assert SimulationEngine.MAX_SAFETY_STEPS == 1000

    @pytest.mark.asyncio
    async def test_unbounded_run_stops_at_the_safety_cap(self, db_session):
        engine = _running_engine(db_session, max_steps=None, MAX_SAFETY_STEPS=4)
        executed = _count_steps(engine)

        await engine._run_loop()

        assert executed == [1, 2, 3, 4]
        engine._complete_run.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_max_steps_below_the_cap_still_wins(self, db_session):
        engine = _running_engine(db_session, max_steps=2, MAX_SAFETY_STEPS=4)
        executed = _count_steps(engine)

        await engine._run_loop()

        assert executed == [1, 2]

    @pytest.mark.asyncio
    async def test_majority_vote_to_end_stops_the_run_before_max_steps(self, db_session):
        engine = _running_engine(db_session, max_steps=50)
        engine.agents = {name: _human(name) for name in ("ada", "bo", "cy")}
        executed: list[int] = []

        async def vote_to_end_on_step_two(stream_callback=None):
            engine.current_step += 1
            executed.append(engine.current_step)
            if engine.current_step == 2:
                engine.world_state["votes"] = {n: {"vote": "end"} for n in ("ada", "bo")}

        engine._execute_step = vote_to_end_on_step_two
        events = []
        engine.on_event = lambda kind, data: events.append(kind)

        await engine._run_loop()

        assert executed == [1, 2]
        assert "consensus_reached" in events
        engine._complete_run.assert_awaited_once()

    @pytest.mark.parametrize(
        "votes",
        [
            {},
            {"ada": {"vote": "end"}},  # fewer than half of the agents voted
            {"ada": {"vote": "end"}, "bo": {"vote": "continue"}, "cy": {"vote": "continue"}},
        ],
    )
    def test_no_consensus_without_a_voting_majority(self, db_session, votes):
        engine = _running_engine(db_session)
        engine.agents = {name: _human(name) for name in ("ada", "bo", "cy")}
        engine.world_state["votes"] = votes

        assert engine._check_consensus() is False

    def test_a_lone_agent_never_forms_a_consensus(self, db_session):
        engine = _running_engine(db_session)
        engine.agents = {"ada": _human("ada")}
        engine.world_state["votes"] = {"ada": {"vote": "end"}}

        assert engine._check_consensus() is False


class TestSceneContext:
    """`_scene_*` keys let agents see who is present; they must not outlive the scene."""

    @staticmethod
    def _runtime(tick):
        return SimpleNamespace(
            agents={"a": _human("Ada", 8), "b": _human("Bo", 3)},
            world_state={"hazard_level": 1},
            scene_director=SceneDirector(max_turns=3),
            current_step=1,
            on_event=lambda kind, data: None,
            _update_agents_in_world_state=lambda: None,
            _update_agent_in_world_state=lambda agent_id: None,
            _tick_single_agent=tick,
        )

    @pytest.mark.asyncio
    async def test_keys_are_visible_during_the_scene_and_gone_after(self):
        seen = []

        async def tick(agent_id, agent, actions, messages, events, stream_callback):
            seen.append(
                (agent_id, rt.world_state["_scene_location"], list(rt.world_state["_scene_participants"]))
            )

        rt = self._runtime(tick)
        await SceneProcessor(rt).run_single_scene("Hill", ["a", "b"], [], [], [])

        assert seen == [("a", "Hill", ["Ada", "Bo"]), ("b", "Hill", ["Ada", "Bo"])]
        assert rt.world_state == {"hazard_level": 1}

    @pytest.mark.asyncio
    async def test_keys_are_removed_even_when_a_turn_raises(self):
        async def tick(agent_id, agent, actions, messages, events, stream_callback):
            raise RuntimeError("model went away")

        rt = self._runtime(tick)
        with pytest.raises(RuntimeError):
            await SceneProcessor(rt).run_single_scene("Hill", ["a", "b"], [], [], [])

        assert rt.world_state == {"hazard_level": 1}


class TestConclusionEnforcement:
    """The per-agent budget (counted in streamed characters) keeps one agent from monopolising a run."""

    @staticmethod
    def _engine(db_session, monkeypatch, tmp_path, **settings):
        from emotionsim.core.config import Settings
        from emotionsim.llm import pipeline_logger, token_logger

        monkeypatch.setattr(pipeline_logger, "LOG_DIR", tmp_path)
        monkeypatch.setattr(pipeline_logger, "PIPELINE_LOG", tmp_path / "pipeline.log")
        stub_logger = SimpleNamespace(
            log_start=AsyncMock(), log_token=AsyncMock(), log_done=AsyncMock(), log_error=AsyncMock()
        )
        monkeypatch.setattr(token_logger, "get_token_logger", AsyncMock(return_value=stub_logger))

        engine = SimulationEngine(run_id="budget", db_session=db_session)
        engine._settings = Settings(_env_file=None, **settings)
        engine.state = SimulationState.RUNNING
        engine.seen_world_states = []

        async def supervised_tick(agent, world_state, messages, actions, msgs, events, stream_callback=None):
            engine.seen_world_states.append(dict(world_state))
            await stream_callback("x" * 40)  # 40 streamed characters
            return SimpleNamespace(actions=[], message=None, reasoning="")

        engine.supervisor.supervised_tick = AsyncMock(side_effect=supervised_tick)
        agent = SimpleNamespace(name="Ada", role="environment", dynamic_state={})
        return engine, agent

    @pytest.mark.asyncio
    async def test_streamed_characters_are_what_the_budget_counts(self, db_session, monkeypatch, tmp_path):
        engine, agent = self._engine(db_session, monkeypatch, tmp_path, agent_max_tokens_per_run=1000)

        await engine._tick_single_agent("a", agent, [], [], [])
        await engine._tick_single_agent("a", agent, [], [], [])

        assert engine._agent_token_counts["a"] == 80

    @pytest.mark.asyncio
    async def test_exhausted_budget_ends_the_agents_ticks(self, db_session, monkeypatch, tmp_path):
        engine, agent = self._engine(db_session, monkeypatch, tmp_path, agent_max_tokens_per_run=100)
        engine._agent_token_counts["a"] = 100

        await engine._tick_single_agent("a", agent, [], [], [])
        await engine._tick_single_agent("a", agent, [], [], [])

        engine.supervisor.supervised_tick.assert_not_awaited()
        assert "a" in engine._agent_concluded

    @pytest.mark.asyncio
    async def test_budget_zero_disables_enforcement(self, db_session, monkeypatch, tmp_path):
        engine, agent = self._engine(db_session, monkeypatch, tmp_path, agent_max_tokens_per_run=0)
        engine._agent_token_counts["a"] = 10**9

        await engine._tick_single_agent("a", agent, [], [], [])

        engine.supervisor.supervised_tick.assert_awaited_once()
        assert "_conclusion_directive" not in engine.seen_world_states[0]

    @pytest.mark.asyncio
    async def test_nearing_the_budget_adds_a_directive_for_that_tick_only(self, db_session, monkeypatch, tmp_path):
        engine, agent = self._engine(
            db_session, monkeypatch, tmp_path, agent_max_tokens_per_run=100, agent_conclude_at_pct=0.5
        )
        engine._agent_token_counts["a"] = 60

        await engine._tick_single_agent("a", agent, [], [], [])

        assert "reach a clear conclusion" in engine.seen_world_states[0]["_conclusion_directive"]
        assert "_conclusion_directive" not in engine.world_state

    @pytest.mark.asyncio
    async def test_stagnant_agent_is_told_to_change_course(self, db_session, monkeypatch, tmp_path):
        engine, agent = self._engine(
            db_session, monkeypatch, tmp_path, agent_max_tokens_per_run=0, agent_max_stagnant_steps=3
        )
        engine._agent_stagnant_steps["a"] = 3

        await engine._tick_single_agent("a", agent, [], [], [])

        assert "decisively different action" in engine.seen_world_states[0]["_conclusion_directive"]
        assert "_conclusion_directive" not in engine.world_state
