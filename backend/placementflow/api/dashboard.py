"""Dashboard API — Aggregate stats and analytics."""

from __future__ import annotations

from fastapi import APIRouter

from placementflow import database as db
from placementflow.models import DashboardStats
from placementflow.orchestrator.state_manager import get_state_manager

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats():
    """Get aggregate dashboard statistics."""
    stats = await db.get_dashboard_stats()

    # Add active agent info
    state_manager = get_state_manager()
    state = state_manager.state
    stats["active_agents"] = [
        a.agent_name for a in state.agents if a.status != "idle"
    ]

    return DashboardStats(**stats)


@router.get("/analytics")
async def get_analytics(student_id: str | None = None, goal_id: str | None = None):
    """Get detailed analytics for placement funnel."""
    stats = await db.get_dashboard_stats()

    # Build funnel data
    funnel = [
        {"stage": "Jobs Discovered", "count": stats.get("total_jobs_found", 0), "color": "#6366f1"},
        {"stage": "Applications Sent", "count": stats.get("total_applications", 0), "color": "#8b5cf6"},
        {"stage": "Interviews Scheduled", "count": stats.get("total_interviews", 0), "color": "#a855f7"},
        {"stage": "Offers Received", "count": stats.get("total_offers", 0), "color": "#22c55e"},
    ]

    # Conversion rates
    total_jobs = stats.get("total_jobs_found", 0)
    total_apps = stats.get("total_applications", 0)
    total_interviews = stats.get("total_interviews", 0)
    total_offers = stats.get("total_offers", 0)

    conversions = {
        "discovery_to_application": (
            round((total_apps / total_jobs) * 100, 1) if total_jobs > 0 else 0
        ),
        "application_to_interview": (
            round((total_interviews / total_apps) * 100, 1) if total_apps > 0 else 0
        ),
        "interview_to_offer": (
            round((total_offers / total_interviews) * 100, 1) if total_interviews > 0 else 0
        ),
    }

    return {
        "funnel": funnel,
        "conversions": conversions,
        "summary": stats,
    }
