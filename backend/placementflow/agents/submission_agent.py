"""Submission Agent — Manages the application submission flow.

Since PlacementFlow cannot auto-submit to real job portals (no browser
automation), this agent:
  1. Identifies applications ready to be submitted
  2. Provides the job URL + tailored materials for manual submission
  3. Tracks which applications have been submitted vs pending

When the user marks an application as submitted (via the frontend),
the status changes from 'ready_to_apply' → 'submitted'.
"""

from __future__ import annotations

import logging

from placementflow.agents.base import BaseAgent, AgentContext
from placementflow import database as db

logger = logging.getLogger(__name__)


class SubmissionAgent(BaseAgent):
    """Agent that manages the application submission queue."""

    @property
    def name(self) -> str:
        return "submission_agent"

    @property
    def description(self) -> str:
        return "Tracks applications ready for submission and provides apply links"

    async def should_run(self, context: AgentContext) -> bool:
        """Run if there are untailored jobs that need submission prep."""
        apps = await db.list_applications(
            goal_id=context.goal_id, status="pending", limit=10
        )
        return len(apps) > 0

    async def think(self, context: AgentContext) -> str:
        """Decide what to do with pending applications."""
        apps = await db.list_applications(
            goal_id=context.goal_id, status="pending", limit=10
        )
        return f"process_pending:{len(apps)} applications ready for submission"

    async def act(self, context: AgentContext, plan: str) -> dict:
        """Move pending applications to ready_to_apply status."""
        apps = await db.list_applications(
            goal_id=context.goal_id, status="pending", limit=10
        )

        results = []
        for app in apps:
            job = await db.get_job(app["job_id"])
            await db.update_application(app["id"], {"status": "ready_to_apply"})

            results.append({
                "application_id": app["id"],
                "job_title": app.get("job_title", ""),
                "company": app.get("company", ""),
                "apply_url": (job or {}).get("url", ""),
                "has_tailored_resume": bool(app.get("tailored_resume")),
                "has_cover_letter": bool(app.get("cover_letter")),
            })

        return {
            "processed": len(results),
            "results": results,
        }

    async def observe(self, context: AgentContext, action_result: dict) -> str:
        """Summarize submission prep."""
        count = action_result.get("processed", 0)
        results = action_result.get("results", [])

        if not results:
            return "No applications pending submission"

        companies = [r["company"] for r in results]
        ready_count = sum(1 for r in results if r["has_tailored_resume"] and r["has_cover_letter"])
        return (
            f"Prepared {count} applications for submission: "
            f"{', '.join(companies)}. "
            f"{ready_count} have both resume and cover letter ready."
        )
