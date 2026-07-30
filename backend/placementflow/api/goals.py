"""Goals API — CRUD operations and orchestrator control for placement goals."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, HTTPException

from placementflow import database as db
from placementflow.models import GoalCreate, GoalResponse, GoalUpdate
from placementflow.orchestrator.orchestrator import get_orchestrator
from placementflow.orchestrator.goal_manager import GoalManager

router = APIRouter(prefix="/api/goals", tags=["goals"])
_goal_manager = GoalManager()


@router.post("")
async def create_goal(data: GoalCreate):
    """Create a new placement goal for a student."""
    # Verify student exists
    student = await db.get_student(data.student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    # Parse goal with LLM for smart extraction
    # OPTIMIZATION: Skip LLM if user already provided structured data
    goal_data = data.model_dump()
    parsed = {}
    if data.description and not data.target_role:
        try:
            parsed = await asyncio.wait_for(
                _goal_manager.parse_goal(data.description, existing=goal_data), timeout=10.0
            )
        except Exception as e:
            logging.getLogger(__name__).warning("Goal parsing timed out or failed: %s", e)
        # Merge LLM-parsed fields if not explicitly provided
        if not goal_data.get("target_role"):
            goal_data["target_role"] = parsed.get("target_role", "")
        if not goal_data.get("tech_stack"):
            goal_data["tech_stack"] = parsed.get("tech_stack", [])
        if not goal_data.get("location_preference"):
            goal_data["location_preference"] = parsed.get("location_preference", "")

    goal = await db.create_goal(goal_data)
    if not goal:
        raise HTTPException(status_code=500, detail="Failed to create goal")

    # Return enriched response with parsed data visible to the user
    resp = GoalResponse(**goal)
    return {
        "goal": resp,
        "parsed": {
            "target_role": parsed.get("target_role", goal.get("target_role", "")),
            "tech_stack": parsed.get("tech_stack", goal.get("tech_stack", [])),
            "location": parsed.get("location_preference", goal.get("location_preference", "")),
        },
        "message": "Goal created successfully",
    }


@router.get("", response_model=list[GoalResponse])
async def list_goals(student_id: str | None = None, status: str | None = None):
    """List all goals, optionally filtered by student or status."""
    goals = await db.list_goals(student_id=student_id, status=status)
    return [GoalResponse(**g) for g in goals]


@router.get("/{goal_id}", response_model=GoalResponse)
async def get_goal(goal_id: str):
    """Get a specific goal by ID."""
    goal = await db.get_goal(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    return GoalResponse(**goal)


@router.patch("/{goal_id}", response_model=GoalResponse)
async def update_goal(goal_id: str, data: GoalUpdate):
    """Update a goal's parameters."""
    existing = await db.get_goal(goal_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Goal not found")

    update_data = data.model_dump(exclude_none=True)
    goal = await db.update_goal(goal_id, update_data)
    if not goal:
        raise HTTPException(status_code=500, detail="Failed to update goal")
    return GoalResponse(**goal)


@router.post("/{goal_id}/start")
async def start_goal(goal_id: str):
    """Start the orchestrator loop for a goal."""
    goal = await db.get_goal(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    orchestrator = get_orchestrator()
    started = await orchestrator.start_goal(goal_id)

    if not started:
        return {"status": "already_running", "message": "Orchestrator is already running for this goal"}

    # Return initial goal status with context so the frontend can show meaningful data
    status = await orchestrator.get_status(goal_id)
    return {
        "status": "started",
        "message": "Orchestrator loop started",
        "goal": {
            "id": goal_id,
            "target_role": goal.get("target_role", ""),
            "status": goal.get("status", "active"),
            "loop_count": goal.get("loop_count", 0),
            "total_jobs_found": goal.get("total_jobs_found", 0),
            "total_applications": goal.get("total_applications", 0),
        },
        "orchestrator": status,
    }


@router.post("/{goal_id}/stop")
async def stop_goal(goal_id: str):
    """Stop the orchestrator loop for a goal."""
    orchestrator = get_orchestrator()
    await orchestrator.stop_goal(goal_id)
    return {"status": "stopped", "message": "Orchestrator loop stopped"}


@router.post("/{goal_id}/pause")
async def pause_goal(goal_id: str):
    """Pause the orchestrator loop for a goal."""
    orchestrator = get_orchestrator()
    await orchestrator.pause_goal(goal_id)
    return {"status": "paused", "message": "Orchestrator loop paused"}


@router.post("/{goal_id}/iterate")
async def run_single_iteration(goal_id: str):
    """Run a single orchestrator iteration (useful for debugging)."""
    goal = await db.get_goal(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    orchestrator = get_orchestrator()
    result = await orchestrator.run_single_iteration(goal_id)
    return result


@router.get("/{goal_id}/status")
async def get_goal_status(goal_id: str):
    """Get the current orchestrator status for a goal."""
    goal = await db.get_goal(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    orchestrator = get_orchestrator()
    return await orchestrator.get_status(goal_id)


@router.get("/{goal_id}/progress")
async def get_goal_progress(goal_id: str):
    """Get progress report for a goal."""
    goal = await db.get_goal(goal_id)
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")

    progress = await _goal_manager.check_progress(goal_id)
    # Add latest agent log details for richer response
    logs = await db.list_agent_logs(goal_id, limit=5)
    progress["recent_activity"] = [
        {
            "agent": log.get("agent_name", ""),
            "action": log.get("action", ""),
            "observation": log.get("observation", ""),
            "duration_ms": log.get("duration_ms", 0),
            "status": log.get("status", ""),
            "iteration": log.get("iteration", 0),
        }
        for log in logs
    ] if logs else []
    return progress
