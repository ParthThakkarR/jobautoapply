"""Search Agent — Discovers jobs matching student criteria.

Responsibilities:
  - Build search queries from goal parameters
  - Search multiple job boards
  - Deduplicate results
  - Store discovered jobs in database
"""

from __future__ import annotations

import logging

from placementflow.agents.base import BaseAgent, AgentContext
from placementflow.services.job_search import search_jobs
from placementflow import database as db

logger = logging.getLogger(__name__)


class SearchAgent(BaseAgent):
    """Agent that finds jobs matching student criteria."""

    @property
    def name(self) -> str:
        return "search_agent"

    @property
    def description(self) -> str:
        return "Searches job boards to find positions matching student goals"

    async def should_run(self, context: AgentContext) -> bool:
        """Run if we have a goal to search for."""
        return bool(context.goal_description or context.target_role)

    async def think(self, context: AgentContext) -> str:
        """Build a search strategy based on the goal."""
        query_parts = []
        if context.target_role:
            query_parts.append(context.target_role)
        if context.tech_stack:
            query_parts.append(" ".join(context.tech_stack[:3]))
        if not query_parts and context.goal_description:
            query_parts.append(context.goal_description)

        query = " ".join(query_parts)
        return f"search:{query}"

    async def act(self, context: AgentContext, plan: str) -> dict:
        """Execute the job search."""
        # Extract query from plan
        query = plan.replace("search:", "").strip()
        if not query:
            query = context.target_role or context.goal_description

        # Search for jobs
        jobs = await search_jobs(
            query=query,
            location=context.location_preference or None,
            tech_stack=context.tech_stack or None,
            count=25,
        )

        # Store jobs in database
        jobs_to_store = []
        for job in jobs:
            job["goal_id"] = context.goal_id
            jobs_to_store.append(job)

        stored_count = await db.create_jobs_bulk(jobs_to_store)

        return {
            "query": query,
            "total_found": len(jobs),
            "stored": stored_count,
            "jobs": jobs[:5],  # Return first 5 for observation
        }

    async def observe(self, context: AgentContext, action_result: dict) -> str:
        """Summarize search results."""
        query = action_result.get("query", "")
        total = action_result.get("total_found", 0)
        stored = action_result.get("stored", 0)

        # Update context
        context.jobs_found += stored

        return (
            f"Searched for '{query}': found {total} jobs, "
            f"{stored} new jobs stored in database"
        )
