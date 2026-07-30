"""Tailoring Agent — Generates personalized resumes and cover letters.

Responsibilities:
  - Customize resume for each job
  - Write targeted cover letters
  - Generate LinkedIn connection notes
  - Create application in database
"""

from __future__ import annotations

import logging

from placementflow.agents.base import BaseAgent, AgentContext
from placementflow.services.llm_client import llm_call, llm_json
from placementflow.services.resume_template import render_resume_html
from placementflow import database as db

logger = logging.getLogger(__name__)


class TailoringAgent(BaseAgent):
    """Agent that tailors resume and generates cover letters per job."""

    @property
    def name(self) -> str:
        return "tailoring_agent"

    @property
    def description(self) -> str:
        return "Creates personalized resumes and cover letters for each job"

    async def should_run(self, context: AgentContext) -> bool:
        """Run if there are matched jobs that haven't been tailored yet."""
        jobs = await db.list_jobs(context.goal_id, status="matched", limit=5)
        # Only tailor high-scoring jobs
        high_score = [j for j in jobs if (j.get("match_score") or 0) >= 50]
        return len(high_score) > 0

    async def think(self, context: AgentContext) -> str:
        """Decide which jobs to tailor for."""
        jobs = await db.list_jobs(context.goal_id, status="matched", limit=5)
        high_score = [j for j in jobs if (j.get("match_score") or 0) >= 50]
        high_score.sort(key=lambda j: j.get("match_score", 0), reverse=True)
        return f"tailor_top:{len(high_score)} jobs (score >= 50)"

    async def act(self, context: AgentContext, plan: str) -> dict:
        """Generate tailored materials for top-matched jobs."""
        jobs = await db.list_jobs(context.goal_id, status="matched", limit=5)
        high_score = [j for j in jobs if (j.get("match_score") or 0) >= 50]
        high_score.sort(key=lambda j: j.get("match_score", 0), reverse=True)

        # Fetch student details for template rendering
        student = await db.get_student(context.student_id) or {}

        # Batch-generate all cover letters + resumes in 2 calls instead of N*2
        cover_letters = await self._generate_cover_letters_batch(context, high_score)
        tailored_resumes = await self._tailor_resumes_batch(context, high_score)

        results = []
        for i, job in enumerate(high_score):
            cover_letter = cover_letters[i] if i < len(cover_letters) else ""
            tailored_data = tailored_resumes[i] if i < len(tailored_resumes) else {}

            # Render to HTML
            tailored_resume_html = render_resume_html(student, tailored_data) if tailored_data else ""

            # Create application record
            app = await db.create_application({
                "job_id": job["id"],
                "goal_id": context.goal_id,
                "student_id": context.student_id,
                "tailored_resume": tailored_resume_html,
                "cover_letter": cover_letter,
            })

            # Update job status
            await db.update_job(job["id"], {"status": "tailored"})

            results.append({
                "job_id": job["id"],
                "title": job["title"],
                "company": job["company"],
                "application_id": app["id"] if app else None,
                "cover_letter_length": len(cover_letter),
            })

        return {"tailored": len(results), "results": results}

    async def observe(self, context: AgentContext, action_result: dict) -> str:
        """Summarize tailoring results."""
        count = action_result.get("tailored", 0)
        results = action_result.get("results", [])
        context.applications_submitted += count

        if not results:
            return "No jobs qualified for tailoring (need match score >= 50)"

        companies = [r["company"] for r in results]
        return (
            f"Tailored materials for {count} jobs: "
            f"{', '.join(companies)}. "
            f"Cover letters and customized resumes created."
        )

    async def _generate_cover_letters_batch(self, context: AgentContext, jobs: list[dict]) -> list[str]:
        """Generate cover letters for ALL jobs in a single LLM call."""
        if not jobs:
            return []

        job_descriptions = []
        for i, job in enumerate(jobs):
            job_descriptions.append(
                f"JOB {i}: {job.get('title', '')} at {job.get('company', '')}\n"
                f"   Description: {(job.get('description', '') or '')[:1500]}\n"
                f"   Tech Stack: {', '.join(job.get('tech_stack', []))}"
            )

        prompt = f"""Write targeted cover letters for MULTIPLE job applications.

APPLICANT BACKGROUND:
- Skills: {', '.join(context.skills[:10]) if context.skills else 'See resume'}
- Experience: {context.experience_years} years
- Resume: {context.resume_text[:2000] if context.resume_text else 'Not provided'}

JOBS:
{chr(10).join(job_descriptions)}

Return a JSON ARRAY of cover letter strings (one per job, in order):
["Cover letter for JOB 0...", "Cover letter for JOB 1...", ...]

GUIDELINES for each:
- Keep concise (150-250 words)
- Highlight 2-3 specific skills matching the job
- Reference the company by name
- DO NOT fabricate experience
- End with a clear call to action
"""
        try:
            result = await llm_json(prompt, temperature=0.7)
            if isinstance(result, list):
                return [str(item) for item in result[:len(jobs)]]
            if isinstance(result, dict) and "cover_letters" in result:
                return [str(item) for item in result["cover_letters"][:len(jobs)]]
        except Exception as e:
            logger.warning("Batch cover letter generation failed (%s), using fallbacks", e)

        # Fallback: simple template per job
        return [
            f"Dear Hiring Manager,\n\nI am writing to express my interest in the "
            f"{job.get('title', 'position')} role at {job.get('company', 'your company')}. "
            f"With my background in {', '.join(context.tech_stack[:3]) if context.tech_stack else 'software development'}, "
            f"I believe I would be a strong fit.\n\nBest regards"
            for job in jobs
        ]

    async def _tailor_resumes_batch(self, context: AgentContext, jobs: list[dict]) -> list[dict]:
        """Generate tailored resume data for ALL jobs in a single LLM call."""
        if not jobs:
            return []

        job_descriptions = []
        for i, job in enumerate(jobs):
            job_descriptions.append(
                f"JOB {i}: {job.get('title', '')} at {job.get('company', '')}\n"
                f"   Required Tech: {', '.join(job.get('tech_stack', []))}\n"
                f"   Description: {(job.get('description', '') or '')[:1500]}"
            )

        prompt = f"""Optimize this resume for MULTIPLE job postings in a single pass.

ORIGINAL RESUME:
{context.resume_text[:3000] if context.resume_text else 'Not provided'}

TARGET JOBS:
{chr(10).join(job_descriptions)}

Return a JSON ARRAY of optimized resume objects (one per job, in order):
[
    {{
        "target_title": "Job title for JOB 0",
        "profile_summary": "2-4 sentence tailored summary",
        "education": [{{"degree": "...", "institution": "...", "dates": "...", "gpa": "..."}}],
        "skills": [{{"category": "...", "skills": "..."}}],
        "projects": [{{"title": "...", "role": "...", "tech_stack": "...", "bullets": ["..."]}}],
        "additional": [{{"label": "...", "value": "..."}}]
    }},
    ...
]

INSTRUCTIONS:
- Reorder skills to prioritize job-relevant ones
- Rephrase experience bullets to highlight relevant achievements
- Add relevant keywords naturally
- DO NOT fabricate experience or skills
- Keep all factual information accurate
"""
        try:
            result = await llm_json(prompt, temperature=0.3)
            if isinstance(result, list):
                return [dict(item) if isinstance(item, dict) else {} for item in result[:len(jobs)]]
            if isinstance(result, dict):
                return [result]
        except Exception as e:
            logger.warning("Batch resume tailoring failed (%s), using empty fallback", e)

        return [{} for _ in jobs]
