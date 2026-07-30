"""Matching Agent — Scores resume fit against each job.

Responsibilities:
  - Compare resume skills to job requirements
  - Calculate match score (0-100)
  - Identify skill gaps
  - Rank jobs by fit
"""

from __future__ import annotations

import logging
from typing import Any

from placementflow.agents.base import BaseAgent, AgentContext
from placementflow.services.llm_client import llm_json
from placementflow import database as db

logger = logging.getLogger(__name__)


class MatchingAgent(BaseAgent):
    """Agent that scores how well a student matches each job."""

    @property
    def name(self) -> str:
        return "matching_agent"

    @property
    def description(self) -> str:
        return "Scores resume-job fit and ranks positions by match quality"

    async def should_run(self, context: AgentContext) -> bool:
        """Run if there are unscored jobs."""
        jobs = await db.list_jobs(context.goal_id, status="discovered", limit=5)
        return len(jobs) > 0

    async def think(self, context: AgentContext) -> str:
        """Decide how many jobs to score."""
        jobs = await db.list_jobs(context.goal_id, status="discovered", limit=10)
        return f"score_batch:{len(jobs)} unscored jobs"

    async def act(self, context: AgentContext, plan: str) -> dict:
        """Score all unscored jobs in a SINGLE batch LLM call."""
        jobs = await db.list_jobs(context.goal_id, status="discovered", limit=10)

        if not jobs:
            return {"scored": 0, "results": []}

        results = await self._score_jobs_batch(context, jobs)
        if isinstance(results, dict):
            results = [results]

        for score_data in results:
            job_id = score_data.get("job_id", "")
            job = next((j for j in jobs if j["id"] == job_id), None)
            if not job:
                continue
            match_score = score_data.get("score", 50)
            gap_analysis = score_data.get("gap_analysis", "")

            await db.update_job(job["id"], {
                "match_score": match_score,
                "gap_analysis": gap_analysis,
                "status": "matched",
            })

        return {"scored": len(results), "results": results}

    async def observe(self, context: AgentContext, action_result: dict) -> str:
        """Summarize scoring results."""
        scored = action_result.get("scored", 0)
        results = action_result.get("results", [])

        if not results:
            return "No jobs to score"

        context.jobs_matched += scored

        top = sorted(results, key=lambda x: x.get("score", 0), reverse=True)[:3]
        top_str = ", ".join(
            f"{r['title']}@{r['company']}({r['score']}%)" for r in top
        )

        avg_score = sum(r.get("score", 0) for r in results) / len(results)
        return (
            f"Scored {scored} jobs. Average match: {avg_score:.0f}%. "
            f"Top matches: {top_str}"
        )

    async def _score_jobs_batch(self, context: AgentContext, jobs: list[dict]) -> list[dict]:
        """Score ALL jobs in a single LLM call instead of N separate calls.

        Returns a list of score dicts, one per job.
        Falls back to individual scoring if batch fails.
        """
        job_descriptions = []
        for i, job in enumerate(jobs):
            job_descriptions.append(
                f"JOB {i}: \"{job.get('title', '')}\" @ {job.get('company', '')}\n"
                f"   Tech: {', '.join(job.get('tech_stack', []))}\n"
                f"   Location: {job.get('location', '')}\n"
                f"   Description: {(job.get('description', '') or '')[:1500]}"
            )

        jobs_str = "\n\n".join(job_descriptions)

        prompt = f"""Score the student against MULTIPLE job postings in a single batch.

STUDENT PROFILE:
- Skills: {', '.join(context.skills) if context.skills else 'Not specified'}
- Experience: {context.experience_years} years
- Target Role: {context.target_role or 'Not specified'}
- Tech Stack: {', '.join(context.tech_stack) if context.tech_stack else 'Not specified'}

RESUME EXCERPT:
{context.resume_text[:3000] if context.resume_text else 'Not available'}

JOBS TO SCORE:
{jobs_str}

Return a JSON ARRAY of objects (one per job in order):
[
    {{
        "job_id": "JOB_0" (use the JOB 0, JOB 1 labels above),
        "score": <integer 0-100>,
        "gap_analysis": "Brief analysis of how well the student fits",
        "gaps": ["missing skill/requirement 1"],
        "strengths": ["matching strength 1"],
        "recommendation": "apply|maybe|skip"
    }},
    ...
]

Scoring guide:
- 80-100: Strong match, should definitely apply
- 60-79: Good match, worth applying
- 40-59: Partial match, apply if interested
- 0-39: Poor match, likely skip
"""
        try:
            result = await llm_json(prompt, temperature=0.3)
            if isinstance(result, list):
                # Map JOB_0, JOB_1 labels back to actual job IDs
                for i, score_data in enumerate(result):
                    if i < len(jobs):
                        score_data["job_id"] = jobs[i]["id"]
                        score_data["title"] = jobs[i]["title"]
                        score_data["company"] = jobs[i]["company"]
                return result
            if isinstance(result, dict) and "job_id" in result:
                result["job_id"] = jobs[0]["id"]
                result["title"] = jobs[0]["title"]
                result["company"] = jobs[0]["company"]
                return [result]
        except Exception as e:
            logger.warning("Batch scoring failed (%s), falling back to individual scoring", e)

        return [self._fallback_score(context, job) for job in jobs]

    def _fallback_score(self, context: AgentContext, job: dict) -> dict:
        """Simple keyword-based scoring when LLM is unavailable."""
        student_skills = {s.lower() for s in (context.skills or [])}
        student_tech = {t.lower() for t in (context.tech_stack or [])}
        job_tech = {t.lower() for t in (job.get("tech_stack", []))}

        all_student = student_skills | student_tech
        if not job_tech:
            return {"score": 50, "gap_analysis": "No tech requirements listed", "gaps": []}

        overlap = all_student & job_tech
        score = int((len(overlap) / max(len(job_tech), 1)) * 80) + 20  # Base 20

        gaps = list(job_tech - all_student)
        return {
            "score": min(score, 100),
            "gap_analysis": f"{len(overlap)}/{len(job_tech)} required skills matched",
            "gaps": gaps[:5],
            "strengths": list(overlap)[:5],
            "recommendation": "apply" if score >= 60 else "maybe" if score >= 40 else "skip",
        }
