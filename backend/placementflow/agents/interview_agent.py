"""Interview Prep Agent — Generates interview preparation materials.

Responsibilities:
  - Research the company
  - Generate company-specific interview questions
  - Create technical question sets based on job requirements
  - Provide mock interview Q&A
"""

from __future__ import annotations

import logging

from placementflow.agents.base import BaseAgent, AgentContext
from placementflow.services.llm_client import llm_call, llm_json
from placementflow import database as db

logger = logging.getLogger(__name__)


class InterviewAgent(BaseAgent):
    """Agent that prepares students for interviews."""

    @property
    def name(self) -> str:
        return "interview_agent"

    @property
    def description(self) -> str:
        return "Creates interview preparation materials and mock questions"

    async def should_run(self, context: AgentContext) -> bool:
        """Run if there are applications with interview status."""
        apps = await db.list_applications(
            goal_id=context.goal_id, status="interview_scheduled"
        )
        # Also run for tailored jobs to prepare proactively
        tailored_jobs = await db.list_jobs(context.goal_id, status="tailored", limit=3)
        return len(apps) > 0 or len(tailored_jobs) > 0

    async def think(self, context: AgentContext) -> str:
        """Decide which interviews to prepare for."""
        apps = await db.list_applications(
            goal_id=context.goal_id, status="interview_scheduled"
        )
        if apps:
            return f"prep_interviews:{len(apps)} scheduled interviews"

        tailored = await db.list_jobs(context.goal_id, status="tailored", limit=3)
        if tailored:
            return f"proactive_prep:{len(tailored)} potential interviews"

        return "no_prep_needed"

    async def act(self, context: AgentContext, plan: str) -> dict:
        """Generate interview prep materials."""
        if plan.startswith("prep_interviews"):
            apps = await db.list_applications(
                goal_id=context.goal_id, status="interview_scheduled"
            )
            jobs = []
            for app in apps:
                job = await db.get_job(app["job_id"])
                if job:
                    jobs.append(job)
        else:
            jobs = await db.list_jobs(context.goal_id, status="tailored", limit=3)

        results = []
        for job in jobs[:3]:
            prep = await self._generate_prep(context, job)
            results.append({
                "job_id": job["id"],
                "title": job["title"],
                "company": job["company"],
                "prep": prep,
            })

        return {"prepared": len(results), "results": results}

    async def observe(self, context: AgentContext, action_result: dict) -> str:
        """Summarize prep results."""
        count = action_result.get("prepared", 0)
        results = action_result.get("results", [])

        if not results:
            return "No interviews to prepare for"

        companies = [r["company"] for r in results]
        return (
            f"Interview prep generated for {count} companies: "
            f"{', '.join(companies)}. "
            f"Includes company research, technical questions, and behavioral scenarios."
        )

    async def _generate_prep(self, context: AgentContext, job: dict) -> dict:
        """Generate comprehensive interview prep for one job."""
        prompt = f"""Create interview preparation materials for this position.

POSITION: {job.get('title', '')} at {job.get('company', '')}
TECH STACK: {', '.join(job.get('tech_stack', []))}
JOB DESCRIPTION: {(job.get('description', '') or '')[:3000]}

STUDENT BACKGROUND:
- Skills: {', '.join(context.skills[:10]) if context.skills else 'General'}
- Experience: {context.experience_years} years

Generate a JSON object with:
{{
    "company_research": "2-3 paragraphs about the company, culture, recent news",
    "technical_questions": [
        {{"question": "...", "expected_answer": "...", "difficulty": "easy|medium|hard"}}
    ],
    "behavioral_questions": [
        {{"question": "...", "sample_answer": "...", "tips": "..."}}
    ],
    "system_design_topics": ["topic1", "topic2"],
    "tips": ["tip1", "tip2", "tip3"],
    "red_flags_to_avoid": ["flag1", "flag2"],
    "questions_to_ask": ["question1", "question2"]
}}

Generate 5 technical questions, 3 behavioral questions, and at least 3 tips.
"""
        try:
            result = await llm_json(prompt, temperature=0.5)
            if isinstance(result, dict):
                return result
        except Exception as e:
            logger.error("Interview prep generation failed: %s", e)

        return {
            "company_research": f"Research {job.get('company', 'the company')} before your interview.",
            "technical_questions": [],
            "behavioral_questions": [],
            "system_design_topics": job.get("tech_stack", []),
            "tips": [
                "Research the company thoroughly",
                "Practice coding problems related to the tech stack",
                "Prepare STAR format answers for behavioral questions",
            ],
            "red_flags_to_avoid": ["Being unprepared", "Negativity about past employers"],
            "questions_to_ask": [
                "What does a typical day look like?",
                "What are the biggest challenges for the team?",
            ],
        }
