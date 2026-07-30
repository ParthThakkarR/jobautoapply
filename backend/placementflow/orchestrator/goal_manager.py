"""Goal Manager — Parses, validates, and tracks placement goals.

Translates high-level student goals into structured parameters the
agents can act on. Tracks progress toward goal completion.
"""

from __future__ import annotations

import logging
from typing import Optional

from placementflow import database as db
from placementflow.services.llm_client import llm_json

logger = logging.getLogger(__name__)


class GoalManager:
    """Manages the lifecycle of placement goals."""

    async def parse_goal(self, description: str, existing: dict | None = None) -> dict:
        """Parse a natural language goal into structured parameters.

        OPTIMIZATION: If the user already provided structured data
        (target_role, tech_stack, etc.), skip the LLM call entirely.

        Example: "FSD role at Series B startup in Bangalore, 10-15 LPA"
        → {target_role: "Full Stack Developer", location: "Bangalore", ...}
        """
        # Skip LLM if user already provided structured fields
        if existing and existing.get("target_role"):
            logger.debug("Skipping LLM goal parsing — structured data already provided")
            return {
                "target_role": existing.get("target_role", description),
                "tech_stack": existing.get("tech_stack", []),
                "location_preference": existing.get("location_preference", ""),
                "remote_preference": existing.get("remote_preference", "any"),
                "min_salary": existing.get("min_salary"),
                "max_salary": existing.get("max_salary"),
                "company_type": "any",
                "experience_level": existing.get("experience_level", "fresher"),
                "summary": description,
            }

        prompt = f"""Parse this job search goal into structured parameters.

GOAL: "{description}"

Return a JSON object:
{{
    "target_role": "extracted job title/role",
    "tech_stack": ["tech1", "tech2"],
    "location_preference": "city or remote",
    "remote_preference": "remote|hybrid|onsite|any",
    "min_salary": null or integer (in LPA for India, in K for USD),
    "max_salary": null or integer,
    "company_type": "startup|mid-size|enterprise|any",
    "experience_level": "fresher|junior|mid|senior",
    "summary": "one-line summary of the goal"
}}

Be smart about inferring missing data. If tech_stack isn't mentioned,
infer from the role (e.g., FSD → React, Node.js, etc.).
"""
        try:
            result = await llm_json(prompt, temperature=0.3)
            if isinstance(result, dict):
                return result
        except Exception as e:
            logger.error("Goal parsing failed: %s", e)

        # Fallback: basic extraction
        return {
            "target_role": description,
            "tech_stack": [],
            "location_preference": "",
            "remote_preference": "any",
            "min_salary": None,
            "max_salary": None,
            "company_type": "any",
            "experience_level": "fresher",
            "summary": description,
        }

    async def check_progress(self, goal_id: str) -> dict:
        """Check how much progress has been made toward a goal.

        Returns a progress report with completion percentage and next steps.
        """
        goal = await db.get_goal(goal_id)
        if not goal:
            return {"error": "Goal not found", "progress": 0}

        jobs_found = goal.get("total_jobs_found", 0)
        apps = goal.get("total_applications", 0)
        interviews = goal.get("total_interviews", 0)
        offers = goal.get("total_offers", 0)

        # Calculate progress (weighted)
        progress = 0
        stages = []

        if jobs_found > 0:
            progress += 20
            stages.append(f"✅ {jobs_found} jobs discovered")
        else:
            stages.append("⏳ Job search pending")

        if jobs_found > 0:
            # Check how many are matched
            matched_jobs = await db.list_jobs(goal_id, status="matched")
            if matched_jobs:
                progress += 15
                stages.append(f"✅ {len(matched_jobs)} jobs scored")

        if apps > 0:
            progress += 25
            stages.append(f"✅ {apps} applications prepared")
        elif jobs_found > 0:
            stages.append("⏳ Resume tailoring pending")

        if interviews > 0:
            progress += 25
            stages.append(f"✅ {interviews} interviews scheduled")

        if offers > 0:
            progress += 15
            stages.append(f"🎉 {offers} offer(s) received!")

        # Determine next action
        if offers > 0:
            next_action = "Review and negotiate offers"
        elif interviews > 0:
            next_action = "Prepare for scheduled interviews"
        elif apps > 0:
            next_action = "Follow up on submitted applications"
        elif jobs_found > 0:
            next_action = "Score and tailor for discovered jobs"
        else:
            next_action = "Start job search"

        return {
            "goal_id": goal_id,
            "status": goal.get("status", "active"),
            "progress_percent": min(progress, 100),
            "loop_count": goal.get("loop_count", 0),
            "stages": stages,
            "next_action": next_action,
            "stats": {
                "jobs_found": jobs_found,
                "applications": apps,
                "interviews": interviews,
                "offers": offers,
            },
        }

    async def is_goal_achieved(self, goal_id: str) -> bool:
        """Check if a goal has been achieved (received an offer)."""
        goal = await db.get_goal(goal_id)
        if not goal:
            return False
        return goal.get("total_offers", 0) > 0

    async def should_continue(self, goal_id: str) -> tuple[bool, str]:
        """Determine if the orchestrator should keep running.

        Returns:
            (should_continue, reason)
        """
        goal = await db.get_goal(goal_id)
        if not goal:
            return False, "Goal not found"

        if goal.get("status") != "active":
            return False, f"Goal status is {goal.get('status')}"

        if await self.is_goal_achieved(goal_id):
            return False, "Goal achieved — offer received!"

        loop_count = goal.get("loop_count", 0)
        max_loops = goal.get("max_loops", 100)
        if loop_count >= max_loops:
            return False, f"Max iterations reached ({max_loops})"

        return True, "Continue processing"
