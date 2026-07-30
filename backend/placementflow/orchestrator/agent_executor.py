"""Agent Executor — Runs a single agent step with logging and state tracking.

Wraps agent execution with:
  - Pre/post state snapshots
  - Database logging
  - State manager updates
  - Error handling
"""

from __future__ import annotations

import logging
import time

from placementflow.agents.base import BaseAgent, AgentContext, AgentResult
from placementflow.orchestrator.state_manager import get_state_manager
from placementflow import database as db

logger = logging.getLogger(__name__)


class AgentExecutor:
    """Executes agent steps with full logging and state tracking."""

    def __init__(self):
        self._state_manager = get_state_manager()

    async def execute(
        self, agent: BaseAgent, context: AgentContext
    ) -> AgentResult:
        """Run a single agent through its think→act→observe cycle.

        Updates state manager in real-time and logs results to database.
        """
        agent_name = agent.name
        iteration = context.iteration

        # Update state: agent starting
        await self._state_manager.update_agent_state(
            agent_name=agent_name,
            status="thinking",
            iteration=iteration,
            goal_id=context.goal_id,
        )
        await self._state_manager.set_current_agent(agent_name)

        # Capture state before
        state_before = {
            "jobs_found": context.jobs_found,
            "jobs_matched": context.jobs_matched,
            "applications_submitted": context.applications_submitted,
            "interviews_scheduled": context.interviews_scheduled,
        }

        # Execute the agent
        result = await agent.run(context)

        # Capture state after
        state_after = {
            "jobs_found": context.jobs_found,
            "jobs_matched": context.jobs_matched,
            "applications_submitted": context.applications_submitted,
            "interviews_scheduled": context.interviews_scheduled,
        }

        # Update state: agent done
        await self._state_manager.update_agent_state(
            agent_name=agent_name,
            status="idle" if result.success else "error",
            thought=result.thought,
            action=result.action,
            observation=result.observation,
            iteration=iteration,
        )

        # Log to database
        try:
            await db.create_agent_log({
                "goal_id": context.goal_id,
                "iteration": iteration,
                "agent_name": agent_name,
                "action": result.action,
                "thought": result.thought,
                "observation": result.observation,
                "state_before": state_before,
                "state_after": state_after,
                "duration_ms": result.duration_ms,
                "status": "success" if result.success else "error",
                "error_message": result.error if not result.success else None,
            })
        except Exception as e:
            logger.error("Failed to log agent result: %s", e)

        return result
