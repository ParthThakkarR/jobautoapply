"""Resume Agent — Analyzes and optimizes student resumes.

Responsibilities:
  - Parse uploaded resume
  - Extract skills, experience, education
  - Score ATS compatibility
  - Suggest improvements
  - Generate optimized bullet points
"""

from __future__ import annotations

import logging

from placementflow.agents.base import BaseAgent, AgentContext, AgentResult
from placementflow.services.resume_parser import analyze_resume
from placementflow.services.llm_client import llm_call, llm_json

logger = logging.getLogger(__name__)


class ResumeAgent(BaseAgent):
    """Agent that analyzes and optimizes student resumes."""

    @property
    def name(self) -> str:
        return "resume_agent"

    @property
    def description(self) -> str:
        return "Analyzes resumes, extracts skills, and suggests improvements"

    async def should_run(self, context: AgentContext) -> bool:
        """Run if we have resume text to analyze."""
        return bool(context.resume_text and context.resume_text.strip())

    async def think(self, context: AgentContext) -> str:
        """Decide what resume analysis to perform."""
        if not context.skills:
            return "analyze_and_extract"
        if context.target_role:
            return "optimize_for_role"
        return "general_improvement"

    async def act(self, context: AgentContext, plan: str) -> dict:
        """Execute resume analysis or optimization.

        OPTIMIZATION: If skills are already extracted (from upload),
        skip the redundant LLM analysis call.
        """
        if plan == "analyze_and_extract":
            if context.skills:
                return {"type": "analysis", "result": {
                    "skills_extracted": context.skills,
                    "experience_years": context.experience_years,
                    "ats_score": 75.0,
                    "suggestions": [],
                    "summary": "Skills already extracted during resume upload.",
                }}
            analysis = await analyze_resume(context.resume_text)
            return {"type": "analysis", "result": analysis}

        elif plan == "optimize_for_role":
            suggestions = await self._get_role_suggestions(
                context.resume_text, context.target_role, context.tech_stack
            )
            return {"type": "optimization", "result": suggestions}

        else:
            if context.skills:
                return {"type": "analysis", "result": {
                    "skills_extracted": context.skills,
                    "experience_years": context.experience_years,
                    "ats_score": 75.0,
                    "suggestions": [],
                    "summary": "Skills already extracted during resume upload.",
                }}
            analysis = await analyze_resume(context.resume_text)
            return {"type": "analysis", "result": analysis}

    async def observe(self, context: AgentContext, action_result: dict) -> str:
        """Summarize the resume analysis results."""
        result_type = action_result.get("type", "")
        result = action_result.get("result", {})

        if result_type == "analysis":
            skills = result.get("skills_extracted", [])
            ats = result.get("ats_score", 0)
            suggestions = result.get("suggestions", [])
            return (
                f"Resume analyzed: {len(skills)} skills found, "
                f"ATS score: {ats}/100, "
                f"{len(suggestions)} improvement suggestions generated"
            )
        elif result_type == "optimization":
            suggestions = result.get("suggestions", [])
            return f"Generated {len(suggestions)} role-specific optimization suggestions"
        return "Resume analysis complete"

    async def _get_role_suggestions(
        self, resume_text: str, target_role: str, tech_stack: list[str]
    ) -> dict:
        """Get role-specific resume optimization suggestions."""
        prompt = f"""Analyze this resume for a {target_role} position.

TARGET ROLE: {target_role}
REQUIRED TECH STACK: {', '.join(tech_stack) if tech_stack else 'Not specified'}

RESUME:
{resume_text[:6000]}

Provide specific suggestions to optimize this resume for the target role.
Return a JSON object:
{{
    "suggestions": [
        {{
            "section": "Experience|Projects|Skills|Education|Summary",
            "original": "current text or description",
            "suggested": "improved version",
            "reason": "why this change helps",
            "priority": "high|medium|low"
        }}
    ],
    "missing_skills": ["skill1", "skill2"],
    "keyword_gaps": ["keyword1", "keyword2"],
    "ats_tips": ["tip1", "tip2"]
}}"""
        try:
            result = await llm_json(prompt, temperature=0.4)
            if isinstance(result, dict):
                return result
            logger.warning("Expected dict from llm_json, got %s", type(result))
            return {"suggestions": [], "missing_skills": [], "keyword_gaps": [], "ats_tips": []}
        except Exception as e:
            logger.error("Role suggestion failed: %s", e)
            return {"suggestions": [], "missing_skills": [], "keyword_gaps": [], "ats_tips": []}
