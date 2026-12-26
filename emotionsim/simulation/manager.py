"""Simulation Manager - manages multiple concurrent runs"""
import asyncio
import logging
from typing import Any, Callable

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from emotionsim.simulation.engine import SimulationEngine
from emotionsim.models.scenario import Scenario
from emotionsim.models.run import Run, RunStatus
from emotionsim.core.config import get_settings
from emotionsim.llm.router import backend_override

logger = logging.getLogger(__name__)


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

        # Per-run LLM backend choice (never written to the shared settings)
        self._run_backends: dict[str, str] = {}

    @classmethod
    def get_instance(cls) -> "SimulationManager":
        """Get singleton instance"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def create_run(
        self,
        db: AsyncSession,
        scenario_id: str,
        seed: int | None = None,
        max_steps: int | None = None,
        llm_backend: str | None = None,
    ) -> Run:
        """Create a new run for a scenario"""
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
        db.add(run)
        await db.commit()
        await db.refresh(run)

        if llm_backend:
            self._run_backends[run.id] = llm_backend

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

        # Create a new dedicated session for this engine
        from emotionsim.core.database import async_session_maker as AsyncSessionLocal
        engine_session = AsyncSessionLocal()

        # Create engine
        engine = SimulationEngine(
            run_id=run_id,
            db_session=engine_session,
            on_event=lambda t, d: self._dispatch_event(run_id, t, d),
        )

        # Build config from scenario
        config = {
            "config": scenario.config,
            "agent_templates": scenario.agent_templates,
            "seed": run.seed,
        }

        # Agents and the engine task pick the run's LLM backend up from the
        # execution context (the task inherits it at creation)
        with backend_override(self._run_backends.get(run_id)):
            # Initialize engine
            await engine.initialize(config)

            self._engines[run_id] = engine

            # Attach datalake logger if enabled
            self._attach_datalake(run_id, scenario.name, run.seed, scenario.config)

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
            with backend_override(self._run_backends.get(run_id)):
                task = asyncio.create_task(engine.resume())
            self._tasks[run_id] = task

    async def stop_run(self, run_id: str) -> None:
        """Stop a simulation"""
        engine = self._engines.get(run_id)
        if engine:
            await engine.stop()

        # Cancel background task
        task = self._tasks.get(run_id)
        if task and not task.done():
            task.cancel()

    async def step_run(self, run_id: str) -> None:
        """Execute single step of a paused simulation"""
        engine = self._engines.get(run_id)
        if engine:
            await engine.step_once()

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
        """Resume all pending or running simulations from database"""
        # Find runs that were interrupted
        query = select(Run).where(Run.status.in_([RunStatus.PENDING, RunStatus.RUNNING]))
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
        # Create a new dedicated session for this engine
        from emotionsim.core.database import async_session_maker as AsyncSessionLocal
        engine_session = AsyncSessionLocal()

        # Create engine with dedicated session
        engine = SimulationEngine(
            run_id=run_id,
            db_session=engine_session,
            on_event=lambda t, d: self._dispatch_event(run_id, t, d),
        )

        with backend_override(self._run_backends.get(run_id)):
            # Load state from DB (using the engine's session)
            await engine.load_from_db()

            self._engines[run_id] = engine

            # Attach datalake logger if enabled
            self._attach_datalake(run_id, f"resumed-{run_id[:8]}")

            # Start in background if it was previously running or pending
            task = asyncio.create_task(engine.start())
            self._tasks[run_id] = task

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
        self._run_backends.pop(run_id, None)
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
