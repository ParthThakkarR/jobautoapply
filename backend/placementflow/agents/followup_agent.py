"""Followup Agent — Tracks application status and sends reminders.

Responsibilities:
  - Monitor application timelines
  - Identify stale applications (no response in 7+ days)
  - Generate followup email drafts
  - Suggest next steps
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone, timedelta

from placementflow.agents.base import BaseAgent, AgentContext
from placementflow.services.llm_client import llm_call
from placementflow import database as db

logger = logging.getLogger(__name__)


class FollowupAgent(BaseAgent):
    """Agent that tracks application status and manages follow-ups."""

    @property
    def name(self) -> str:
        return "followup_agent"

    @property
    def description(self) -> str:
        return "Monitors applications, sends follow-up reminders, tracks deadlines"

    async def should_run(self, context: AgentContext) -> bool:
        """Run if there are submitted applications to track."""
        apps = await db.list_applications(goal_id=context.goal_id, limit=100)
        submitted = [a for a in apps if a.get("status") in ("submitted", "pending")]
        return len(submitted) > 0

    async def think(self, context: AgentContext) -> str:
        """Check which applications need follow-up."""
        apps = await db.list_applications(goal_id=context.goal_id, limit=100)
        submitted = [a for a in apps if a.get("status") in ("submitted", "pending")]

        stale = []
        now = datetime.now(timezone.utc)
        for app in submitted:
            created = app.get("created_at", "")
            if created:
                try:
                    created_dt = datetime.fromisoformat(created)
                    days_old = (now - created_dt).days
                    if days_old >= 7 and app.get("follow_up_count", 0) < 3:
                        stale.append(app)
                except (ValueError, TypeError):
                    pass

        if stale:
            return f"followup:{len(stale)} stale applications need attention"
        return f"monitor:{len(submitted)} applications being tracked"

    async def act(self, context: AgentContext, plan: str) -> dict:
        """Generate follow-ups or status updates."""
        apps = await db.list_applications(goal_id=context.goal_id, limit=100)
        submitted = [a for a in apps if a.get("status") in ("submitted", "pending")]

        now = datetime.now(timezone.utc)
        followups = []
        tracked = []

        for app in submitted:
            created = app.get("created_at", "")
            days_old = 0
            if created:
                try:
                    created_dt = datetime.fromisoformat(created)
                    days_old = (now - created_dt).days
                except (ValueError, TypeError):
                    pass

            if days_old >= 7 and app.get("follow_up_count", 0) < 3:
                # Generate followup email
                email_draft = await self._generate_followup(context, app)
                followups.append({
                    "application_id": app["id"],
                    "job_title": app.get("job_title", ""),
                    "company": app.get("company", ""),
                    "days_old": days_old,
                    "followup_number": app.get("follow_up_count", 0) + 1,
                    "email_draft": email_draft,
                })

                # Update follow-up count
                await db.update_application(app["id"], {
                    "follow_up_count": app.get("follow_up_count", 0) + 1,
                    "last_follow_up": now.isoformat(),
                })
            else:
                tracked.append({
                    "application_id": app["id"],
                    "job_title": app.get("job_title", ""),
                    "company": app.get("company", ""),
                    "days_old": days_old,
                    "status": app.get("status", ""),
                })

        return {
            "followups_generated": len(followups),
            "being_tracked": len(tracked),
            "followups": followups,
            "tracked": tracked,
        }

    async def observe(self, context: AgentContext, action_result: dict) -> str:
        """Summarize follow-up activity."""
        followups = action_result.get("followups_generated", 0)
        tracked = action_result.get("being_tracked", 0)

        parts = []
        if followups:
            parts.append(f"{followups} follow-up emails drafted")
        if tracked:
            parts.append(f"{tracked} applications being monitored")

        return ". ".join(parts) if parts else "No applications to track"

    async def _generate_followup(self, context: AgentContext, app: dict) -> str:
        """Generate a follow-up email draft."""
        followup_num = app.get("follow_up_count", 0) + 1
        prompt = f"""Write a professional follow-up email for a job application.

DETAILS:
- Position: {app.get('job_title', 'the position')}
- Company: {app.get('company', 'the company')}
- This is follow-up #{followup_num}
- Application was submitted {app.get('created_at', 'recently')}

GUIDELINES:
- Keep it brief (3-4 sentences)
- Be polite and professional
- Reiterate interest in the role
- Ask about application status
- {'Be more direct since this is a second+ follow-up' if followup_num > 1 else 'Be warm and patient'}
"""
        try:
            return await llm_call(prompt, temperature=0.7, max_tokens=500)
        except Exception as e:
            logger.error("Followup email generation failed: %s", e)
            return (
                f"Dear Hiring Manager,\n\n"
                f"I wanted to follow up on my application for the "
                f"{app.get('job_title', 'position')} role at {app.get('company', 'your company')}. "
                f"I remain very interested in this opportunity and would welcome the chance "
                f"to discuss how I can contribute to your team.\n\n"
                f"Best regards"
            )
