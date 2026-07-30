"""Pipeline control API endpoints."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, BackgroundTasks

from jobautopilot.api.schemas import PipelineRunRequest, PipelineStatusResponse

log = logging.getLogger(__name__)
router = APIRouter()

# In-memory pipeline status (no Redis needed)
_status: dict = {
    "running": False,
    "stage": "idle",
    "progress": 0,
    "message": "Ready",
}


@router.get("/pipeline/status", response_model=PipelineStatusResponse)
async def pipeline_status():
    """Get current pipeline status."""
    return PipelineStatusResponse(**_status)


@router.post("/pipeline/run")
async def run_pipeline(req: PipelineRunRequest, background_tasks: BackgroundTasks):
    """Start the pipeline in the background."""
    if _status["running"]:
        return {"message": "Pipeline is already running", "status": _status}

    def _run():
        _status["running"] = True
        _status["progress"] = 0
        _status["message"] = "Starting pipeline..."

        try:
            from jobautopilot.config import load_env
            from jobautopilot.pipeline import run_pipeline

            load_env()

            stages = req.stages
            total_stages = len(stages)

            for i, stage in enumerate(stages):
                _status["stage"] = stage
                _status["progress"] = int((i / total_stages) * 100)
                _status["message"] = f"Running {stage}..."

                try:
                    run_pipeline(
                        stages=[stage],
                        min_score=req.min_score,
                    )
                except Exception as e:
                    log.exception("Stage %s failed: %s", stage, e)

            _status["progress"] = 100
            _status["message"] = "Pipeline complete!"
            _status["stage"] = "done"
        except Exception as e:
            log.exception("Pipeline failed: %s", e)
            _status["message"] = f"Pipeline failed: {e}"
            _status["stage"] = "error"
        finally:
            _status["running"] = False

    background_tasks.add_task(_run)

    return {"message": "Pipeline started", "stages": req.stages}
