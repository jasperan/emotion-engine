"""Pipeline event logger: ``pipeline.log`` in the run's log folder, tailed by the admin viewer."""

import time

from emotionsim.core.run_logs import append

PIPELINE_LOG = "pipeline.log"


async def log_pipeline_event(event: str) -> None:
    """Append a timestamped event line to the pipeline log of the current run."""
    append(PIPELINE_LOG, f"[{time.strftime('%H:%M:%S')}] {event}")
