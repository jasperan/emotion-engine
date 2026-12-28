"""Simulation Manager - manages multiple concurrent runs"""
import asyncio
import inspect
import logging
from datetime import datetime, timezone
from typing import Any, Callable
from weakref import WeakValueDictionary

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from emotionsim.simulation.engine import SimulationEngine, SimulationState
from emotionsim.models.agent import AgentModel
from emotionsim.models.scenario import Scenario
from emotionsim.models.run import Run, RunStatus
from emotionsim.core.config import get_settings
from emotionsim.llm.router import backend_in_use, backend_override
from emotionsim.scenarios.library import models_named, scenario_dict

logger = logging.getLogger(__name__)

#: The statuses in which each control action makes sense. A finished run allows none.
ALLOWED_IN = {
    "start": (RunStatus.PENDING,),
    "pause": (RunStatus.RUNNING,),
    "resume": (RunStatus.PAUSED,),
    "step": (RunStatus.PAUSED,),
    "stop": (RunStatus.RUNNING, RunStatus.PAUSED),
}


class RunConflict(Exception):
    """The run is in a state that does not allow the action."""


class EngineSession:
    """An engine's database session that tells when no statement is under way.

    A session cannot run two statements at once, and a task cancelled in the middle of one can
    leave its connection holding a lock on the database.
    """

    def __init__(self, session: AsyncSession):
        self._session = session
        self.busy = asyncio.Lock()

    def __getattr__(self, name: str) -> Any:
        found = getattr(self._session, name)
        if not inspect.iscoroutinefunction(found):
            return found

        async def alone(*args: Any, **kwargs: Any) -> Any:
            async with self.busy:
                return await found(*args, **kwargs)

        return alone


class SimulationManager:
    """
    Manages multiple simulation runs across scenarios.
    Provides high-level API for run lifecycle management.
    """

    _instance: "SimulationManager | None" = None

    def __init__(self):
        # Active simulation engines by run_id
        self._engines: dict[str, SimulationEngine] = {}

        # WebSocket event handlers by run_id
        self._event_handlers: dict[str, list[Callable[[str, dict[str, Any]], None]]] = {}

        # Background tasks
        self._tasks: dict[str, asyncio.Task] = {}

        # Datalake loggers by run_id
        self._datalake_loggers: dict[str, Any] = {}

        # Runs in the middle of a single step
        self._stepping: set[str] = set()

        # Held while a run's status is checked and changed; gone when nobody holds it
        self._locks: WeakValueDictionary[str, asyncio.Lock] = WeakValueDictionary()

    @classmethod
    def get_instance(cls) -> "SimulationManager":
        """Get singleton instance"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def lock(self, run_id: str) -> asyncio.Lock:
        """The lock under which a run's status is checked and changed."""
        return self._locks.setdefault(run_id, asyncio.Lock())

    async def control(self, db: AsyncSession, run_id: str, action: str) -> None:
        """Start, pause, resume, stop or step a run, or raise RunConflict if its status forbids it."""
        async with self.lock(run_id):
            if action == "stop":  # before the status is read, or the run could finish in between
                await self._halt(run_id)
            run = await db.get(Run, run_id, populate_existing=True)
            if run is None:
                raise RunConflict(f"Cannot {action} this run: it was deleted.")
            if run.status not in ALLOWED_IN[action]:
                status = "not started" if run.status == RunStatus.PENDING else run.status.value
                raise RunConflict(f"Cannot {action} this run: it is {status}.")
            if run.status == RunStatus.RUNNING and run_id not in self._engines:
                raise RunConflict(f"Cannot {action} this run: it is not going on in this server.")
            if run_id in self._stepping and action != "stop":
                raise RunConflict(f"Cannot {action} this run: it is in the middle of a step.")

            if action == "start":
                await self.start_run(db, run_id)
            elif action == "pause":
                await self.pause_run(run_id)
            elif action == "resume":
                await self.resume_run(db, run_id)
            elif action == "stop":
                await self.stop_run(run_id)
                if run_id not in self._engines:  # paused before the server was restarted
                    run.status = RunStatus.CANCELLED
                    run.completed_at = datetime.now(timezone.utc)
                    await db.commit()
                    self._dispatch_event(run_id, "run_stopped", {"step": run.current_step})
            else:
                step = await self._begin_step(db, run)
        if action == "step":  # without the lock: a step can take minutes, and stop must get through
            await asyncio.wait({step})
            if step.cancelled():
                raise RunConflict("The run was stopped during the step.")
            step.result()

    async def create_run(
        self,
        db: AsyncSession,
        scenario_id: str,
        seed: int | None = None,
        max_steps: int | None = None,
        llm_backend: str | None = None,
        grounded: bool | None = None,
    ) -> Run:
        """Create a new run for a scenario. What is None comes from the scenario or the settings."""
        # Get scenario
        scenario = await db.get(Scenario, scenario_id)
        if not scenario:
            raise ValueError(f"Scenario {scenario_id} not found")

        # Create run record
        run = Run(
            scenario_id=scenario_id,
            seed=seed,
            max_steps=max_steps or scenario.config.get("max_steps", 100),
            status=RunStatus.PENDING,
        )
        # Settled now and stored, so that a restart with other settings does not change the run
        run.remember(grounded=get_settings().grounded_agents_enabled is True if grounded is None else grounded)
        if llm_backend:
            run.remember(requested_backend=llm_backend)
        db.add(run)
        await db.commit()
        await db.refresh(run)

        return run

    async def start_run(
        self,
        db: AsyncSession,
        run_id: str,
    ) -> SimulationEngine:
        """Start a simulation run"""
        # Get run and scenario
        run = await db.get(Run, run_id)
        if not run:
            raise ValueError(f"Run {run_id} not found")

        scenario = await db.get(Scenario, run.scenario_id)
        if not scenario:
            raise ValueError(f"Scenario {run.scenario_id} not found")

        with backend_override(run.record.get("requested_backend")):
            used = await asyncio.to_thread(backend_in_use, models_named(scenario.agent_templates))
        # Before the engine's session reads the row, or the engine would write the record away
        run.remember(**used, scenario=scenario_dict(scenario))
        await db.commit()

        # Create a new dedicated session for this engine
        from emotionsim.core.database import async_session_maker as AsyncSessionLocal
        engine_session = EngineSession(AsyncSessionLocal())

        # Create engine
        engine = SimulationEngine(
            run_id=run_id,
            db_session=engine_session,
            on_event=lambda t, d: self._dispatch_event(run_id, t, d),
        )

        # Build config from scenario
        config = {
            "config": {**scenario.config, "max_steps": run.max_steps},
            "agent_templates": scenario.agent_templates,
            "seed": run.seed,
            "grounded": run.grounded,
            "description": scenario.description,
        }

        # Agents and the engine task pick the run's LLM backend up from the
        # execution context (the task inherits it at creation)
        with backend_override(run.record.get("requested_backend")):
            # Initialize engine
            await engine.initialize(config)

            self._engines[run_id] = engine

            # Attach datalake logger if enabled
            self._attach_datalake(run_id, scenario.name, run.seed, scenario.config)

            run.status = RunStatus.RUNNING
            await db.commit()

            # Start in background
            task = asyncio.create_task(engine.start())
            self._tasks[run_id] = task

        return engine

    async def pause_run(self, run_id: str) -> None:
        """Pause a running simulation"""
        engine = self._engines.get(run_id)
        if engine:
            await engine.pause()

    async def resume_run(self, db: AsyncSession, run_id: str) -> None:
        """Resume a paused simulation"""
        engine = self._engines.get(run_id)
        if engine:
            run = await db.get(Run, run_id)
            run.status = RunStatus.RUNNING
            await db.commit()
            with backend_override(run.record.get("requested_backend")):
                task = asyncio.create_task(engine.resume())
            self._tasks[run_id] = task
        else:  # paused before the server was restarted
            await self.resume_run_from_db(db, run_id)

    async def stop_run(self, run_id: str) -> None:
        """Stop a simulation"""
        await self._halt(run_id)
        engine = self._engines.get(run_id)
        if engine:
            await engine.stop()

    async def _halt(self, run_id: str) -> None:
        """Cancel what the run is doing, between two statements, and wait until it is over"""
        engine, task = self._engines.get(run_id), self._tasks.get(run_id)
        if engine is None or task is None:
            return
        while not task.done():
            # Until Python 3.12, asyncio.wait_for drops a cancellation that comes as it finishes.
            # Then the flag still prevents another step, and the next round cancels again.
            engine._stop_requested = True
            async with engine.db.busy:
                task.cancel()
            await asyncio.wait({task}, timeout=0.5)  # without the lock: the task may need it once more

    async def _begin_step(self, db: AsyncSession, run: Run) -> asyncio.Task:
        """Start a single step of a paused run, as a task that stop_run can cancel"""
        engine = self._engines.get(run.id)
        if engine is None:  # paused before the server was restarted
            engine = await self._load_engine(db, run.id)
            engine.state = SimulationState.PAUSED

        async def step() -> None:
            await engine.step_once()
            if engine.max_steps and engine.current_step >= engine.max_steps:
                await engine.start()  # no steps left, so this only completes the run

        with backend_override(run.record.get("requested_backend")):
            task = asyncio.create_task(step())
        self._stepping.add(run.id)
        task.add_done_callback(lambda _, run_id=run.id: self._stepping.discard(run_id))
        self._tasks[run.id] = task
        return task

    def get_engine(self, run_id: str) -> SimulationEngine | None:
        """Get engine for a run"""
        return self._engines.get(run_id)

    def get_run_status(self, run_id: str) -> dict[str, Any]:
        """Get current status of a run"""
        engine = self._engines.get(run_id)
        if not engine:
            return {"status": "not_found"}

        return {
            "status": engine.state.value,
            "current_step": engine.current_step,
            "max_steps": engine.max_steps,
            "agent_count": len(engine.agents),
            "world_state": engine.world_state,
        }

    def subscribe(
        self,
        run_id: str,
        handler: Callable[[str, dict[str, Any]], None],
    ) -> None:
        """Subscribe to events for a run"""
        if run_id not in self._event_handlers:
            self._event_handlers[run_id] = []
        self._event_handlers[run_id].append(handler)

    def unsubscribe(
        self,
        run_id: str,
        handler: Callable[[str, dict[str, Any]], None],
    ) -> None:
        """Unsubscribe from events for a run"""
        if run_id in self._event_handlers:
            try:
                self._event_handlers[run_id].remove(handler)
            except ValueError:
                pass

    async def resume_all_active_runs(self, db: AsyncSession) -> int:
        """Resume the runs a restart interrupted. Paused runs and runs nobody started stay as they are."""
        query = select(Run).where(Run.status == RunStatus.RUNNING)
        result = await db.execute(query)
        runs_to_resume = result.scalars().all()

        count = 0
        for run in runs_to_resume:
            try:
                # Reconstruct engine and start it
                await self.resume_run_from_db(db, run.id)
                count += 1
            except Exception as e:
                print(f"Failed to resume run {run.id}: {e}")

        return count

    async def resume_run_from_db(self, db: AsyncSession, run_id: str) -> SimulationEngine:
        """Resume a specific run by loading its state from the database"""
        engine = await self._load_engine(db, run_id)
        run = await db.get(Run, run_id)
        run.status = RunStatus.RUNNING
        await db.commit()
        with backend_override(run.record.get("requested_backend")):
            self._tasks[run_id] = asyncio.create_task(engine.start())
        return engine

    async def _load_engine(self, db: AsyncSession, run_id: str) -> SimulationEngine:
        """Engine with the state a run has in the database, not going yet"""
        run = await db.get(Run, run_id)
        if not run:
            raise ValueError(f"Run {run_id} not found")
        requested = run.record.get("requested_backend")
        kept = run.record.get("scenario")
        stored = (await db.execute(select(AgentModel.model_id).where(AgentModel.run_id == run_id))).scalars()
        wanted = models_named(kept["agent_templates"]) if kept else list(stored)
        with backend_override(requested):
            used = await asyncio.to_thread(backend_in_use, wanted)
        if run.model and run.model.split(", then ")[-1] != used["model"]:  # the server has another model now
            used["model"] = f"{run.model}, then {used['model']}"
        run.remember(**used, grounded=run.grounded)
        await db.commit()

        # Create a new dedicated session for this engine
        from emotionsim.core.database import async_session_maker as AsyncSessionLocal
        engine_session = EngineSession(AsyncSessionLocal())

        # Create engine with dedicated session
        engine = SimulationEngine(
            run_id=run_id,
            db_session=engine_session,
            on_event=lambda t, d: self._dispatch_event(run_id, t, d),
        )

        with backend_override(requested):
            # Load state from DB (using the engine's session)
            await engine.load_from_db()

            self._engines[run_id] = engine

            # Attach datalake logger if enabled
            self._attach_datalake(run_id, f"resumed-{run_id[:8]}")

        return engine

    def _attach_datalake(
        self,
        run_id: str,
        scenario_name: str,
        seed: int | None = None,
        run_config: dict | None = None,
    ) -> None:
        """Attach a datalake logger to a run (logs analytics to Oracle)."""
        settings = get_settings()
        if not settings.datalake_enabled:
            logger.debug("Datalake disabled, skipping logger for run %s", run_id)
            return

        try:
            from emotionsim.datalake.config import DatabaseConfig
            from emotionsim.datalake.logger import DatalakeLogger
            from emotionsim.datalake.store import SimulationStore
            from emotionsim.datalake.worker import DatalakeWorker

            config = DatabaseConfig(
                host=settings.oracle_db_host,
                port=settings.oracle_db_port,
                service_name=settings.oracle_db_service,
                user=settings.oracle_db_user,
                password=settings.oracle_db_password,
            )

            engine = self._engines.get(run_id)
            model = "unknown"
            if engine:
                model = settings.ollama_default_model

            def _build_logger() -> DatalakeLogger:
                # Constructed on the worker thread: the Oracle round trips for
                # create_run must never run on the simulation event loop.
                return DatalakeLogger(
                    run_id=run_id,
                    scenario_name=scenario_name,
                    model=model,
                    fallback_model=settings.ollama_fallback_model,
                    seed=seed,
                    run_config=run_config,
                    store=SimulationStore(config),
                )

            worker = DatalakeWorker(_build_logger)
            self.subscribe(run_id, worker.submit)
            self._datalake_loggers[run_id] = worker
            logger.info("Datalake logger attached to run %s", run_id)
        except Exception as e:
            logger.warning("Failed to attach datalake logger: %s", e)

    def _dispatch_event(
        self,
        run_id: str,
        event_type: str,
        data: dict[str, Any],
    ) -> None:
        """Dispatch event to all subscribers"""
        handlers = self._event_handlers.get(run_id, [])
        for handler in handlers:
            try:
                handler(event_type, data)
            except Exception:
                pass  # Don't let handler errors break the simulation

    def cleanup_run(self, run_id: str) -> None:
        """Clean up resources for a completed run"""
        self._engines.pop(run_id, None)
        self._event_handlers.pop(run_id, None)
        task = self._tasks.pop(run_id, None)
        if task and not task.done():
            task.cancel()

        # Close datalake logger (drains queued events on its worker thread)
        dl_worker = self._datalake_loggers.pop(run_id, None)
        if dl_worker:
            try:
                dl_worker.close()
            except Exception:
                pass
