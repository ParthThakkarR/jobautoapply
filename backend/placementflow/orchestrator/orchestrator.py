"""Orchestrator — THE BRAIN of PlacementFlow.

Coordinates all agents in a ReAct loop:
  1. Assess current state
  2. Decide which agent should run next
  3. Execute the agent
  4. Update state
  5. Check if goal is achieved
  6. Repeat

The orchestrator prevents infinite loops, manages rate limiting,
and ensures agents run in the correct dependency order.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Optional

from placementflow.agents.base import AgentContext, BaseAgent
from placementflow.agents.resume_agent import ResumeAgent
from placementflow.agents.search_agent import SearchAgent
from placementflow.agents.matching_agent import MatchingAgent
from placementflow.agents.tailoring_agent import TailoringAgent
from placementflow.agents.interview_agent import InterviewAgent
from placementflow.agents.followup_agent import FollowupAgent
from placementflow.agents.submission_agent import SubmissionAgent
from placementflow.orchestrator.goal_manager import GoalManager
from placementflow.orchestrator.state_manager import get_state_manager
from placementflow.orchestrator.agent_executor import AgentExecutor
from placementflow.config import get_settings
from placementflow import database as db

logger = logging.getLogger(__name__)


# Agent execution order (dependency chain)
AGENT_PIPELINE = [
    "resume_agent",      # First: analyze resume
    "search_agent",      # Then: find jobs
    "matching_agent",    # Then: score jobs
    "tailoring_agent",   # Then: tailor for top matches
    "interview_agent",   # Then: prep for interviews
    "submission_agent",  # Then: prepare applications for submission
    "followup_agent",    # Finally: track and follow up
]


class Orchestrator:
    """The main orchestration engine for PlacementFlow.

    Coordinates agents through the placement pipeline, making intelligent
    decisions about which agent to run next based on current state.
    """

    def __init__(self):
        self._agents: dict[str, BaseAgent] = {
            "resume_agent": ResumeAgent(),
            "search_agent": SearchAgent(),
            "matching_agent": MatchingAgent(),
            "tailoring_agent": TailoringAgent(),
            "interview_agent": InterviewAgent(),
            "submission_agent": SubmissionAgent(),
            "followup_agent": FollowupAgent(),
        }
        self._goal_manager = GoalManager()
        self._executor = AgentExecutor()
        self._state_manager = get_state_manager()
        self._settings = get_settings()
        self._running_tasks: dict[str, asyncio.Task] = {}

    @property
    def agents(self) -> dict[str, BaseAgent]:
        """Get all registered agents."""
        return self._agents

    async def _build_context(self, goal_id: str) -> AgentContext | None:
        """Build an AgentContext from the database for a given goal."""
        goal = await db.get_goal(goal_id)
        if not goal:
            return None

        student = await db.get_student(goal["student_id"])
        if not student:
            return None

        return AgentContext(
            goal_id=goal_id,
            student_id=goal["student_id"],
            goal_description=goal.get("description", ""),
            target_role=goal.get("target_role", ""),
            tech_stack=goal.get("tech_stack", []),
            location_preference=goal.get("location_preference", ""),
            remote_preference=goal.get("remote_preference", "any"),
            resume_text=student.get("resume_text", ""),
            skills=student.get("skills", []),
            experience_years=student.get("experience_years", 0),
            jobs_found=goal.get("total_jobs_found", 0),
            applications_submitted=goal.get("total_applications", 0),
            interviews_scheduled=goal.get("total_interviews", 0),
            offers_received=goal.get("total_offers", 0),
            iteration=goal.get("loop_count", 0),
        )

    async def _decide_next_agent(self, context: AgentContext) -> str | None:
        """Intelligently decide which agent should run next.

        Uses a state-based decision tree rather than always running
        the full pipeline sequentially.
        """
        # Priority 1: If no resume analyzed yet, start there
        if context.resume_text and not context.skills:
            return "resume_agent"

        # Priority 2: If no jobs found, search
        if context.jobs_found == 0:
            return "search_agent"

        # Priority 3: Check for unscored jobs
        unscored = await db.list_jobs(context.goal_id, status="discovered", limit=1)
        if unscored:
            return "matching_agent"

        # Priority 4: Check for unmatched jobs that need tailoring
        matched = await db.list_jobs(context.goal_id, status="matched", limit=20)
        high_score_matched = [j for j in matched if (j.get("match_score") or 0) >= 50]
        if high_score_matched:
            return "tailoring_agent"

        # Priority 5: Check for pending applications that need submission prep
        pending_apps = await db.list_applications(
            goal_id=context.goal_id, status="pending", limit=5
        )
        if pending_apps:
            return "submission_agent"

        # Priority 6: Check for interviews
        apps_with_interviews = await db.list_applications(
            goal_id=context.goal_id, status="interview_scheduled"
        )
        if apps_with_interviews:
            return "interview_agent"

        # Priority 7: Follow up on submitted applications
        apps = await db.list_applications(goal_id=context.goal_id)
        submitted = [a for a in apps if a.get("status") == "submitted"]
        if submitted and not context.extra.get("followup_done"):
            context.extra["followup_done"] = True
            return "followup_agent"

        # Priority 8: Search for more jobs if we've processed everything
        return "search_agent"

    async def run_single_iteration(self, goal_id: str) -> dict:
        """Run a single iteration of the orchestrator loop.

        Returns:
            Dict with iteration results.
        """
        # Build context
        context = await self._build_context(goal_id)
        if not context:
            return {"error": "Could not build context", "success": False}

        # Increment loop count
        iteration = await db.increment_loop_count(goal_id)
        context.iteration = iteration

        await self._state_manager.set_iteration(iteration)

        # Decide which agent to run
        agent_name = await self._decide_next_agent(context)
        if not agent_name:
            return {"error": "No agent to run", "success": False}

        decision = f"Iteration {iteration}: Running {agent_name}"
        await self._state_manager.set_last_decision(decision)
        logger.info("🧠 Orchestrator: %s", decision)

        # Execute the agent
        agent = self._agents[agent_name]
        result = await self._executor.execute(agent, context)

        return {
            "success": result.success,
            "iteration": iteration,
            "agent": agent_name,
            "action": result.action,
            "thought": result.thought,
            "observation": result.observation,
            "duration_ms": result.duration_ms,
            "error": result.error if not result.success else None,
        }

    async def run_loop(self, goal_id: str) -> None:
        """Run the full orchestrator loop until goal is achieved or max iterations.

        This runs as a background task. Use start_goal() to launch it.
        """
        logger.info("🚀 Starting orchestrator loop for goal %s", goal_id)

        goal = await db.get_goal(goal_id)
        if not goal:
            logger.error("Goal %s not found", goal_id)
            return

        max_loops = goal.get("max_loops", 100)
        await self._state_manager.set_running(goal_id, max_loops)

        try:
            while True:
                # Check if we should continue
                should_continue, reason = await self._goal_manager.should_continue(goal_id)
                if not should_continue:
                    logger.info("🏁 Stopping: %s", reason)
                    await self._state_manager.set_last_decision(f"Stopped: {reason}")
                    break

                # Run one iteration
                result = await self.run_single_iteration(goal_id)

                if not result.get("success"):
                    logger.warning("Iteration failed: %s", result.get("error"))
                    # Don't stop on errors — just cool down and retry
                    await asyncio.sleep(self._settings.LOOP_COOLDOWN_SECONDS * 2)
                    continue

                # Cool down between iterations (rate limiting)
                await asyncio.sleep(self._settings.LOOP_COOLDOWN_SECONDS)

        except asyncio.CancelledError:
            logger.info("Orchestrator loop cancelled for goal %s", goal_id)
        except Exception as e:
            logger.error("Orchestrator loop error: %s", e, exc_info=True)
        finally:
            await self._state_manager.set_stopped()
            logger.info("Orchestrator loop ended for goal %s", goal_id)

    async def start_goal(self, goal_id: str) -> bool:
        """Start the orchestrator loop for a goal (as background task).

        Returns True if started, False if already running.
        """
        if goal_id in self._running_tasks:
            task = self._running_tasks[goal_id]
            if not task.done():
                return False  # Already running

        # Update goal status
        await db.update_goal(goal_id, {"status": "active"})

        # Launch background task
        task = asyncio.create_task(self.run_loop(goal_id))
        self._running_tasks[goal_id] = task
        return True

    async def stop_goal(self, goal_id: str) -> bool:
        """Stop the orchestrator loop for a goal."""
        if goal_id in self._running_tasks:
            task = self._running_tasks[goal_id]
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            del self._running_tasks[goal_id]

        await db.update_goal(goal_id, {"status": "paused"})
        await self._state_manager.set_stopped()
        return True

    async def pause_goal(self, goal_id: str) -> bool:
        """Pause the orchestrator (alias for stop)."""
        return await self.stop_goal(goal_id)

    async def get_status(self, goal_id: str) -> dict:
        """Get the current orchestrator status for a goal."""
        progress = await self._goal_manager.check_progress(goal_id)
        state = self._state_manager.state

        return {
            "is_running": state.is_running and state.current_goal_id == goal_id,
            "progress": progress,
            "current_agent": state.current_agent,
            "iteration": state.iteration,
            "last_decision": state.last_decision,
            "agents": [
                {
                    "name": a.agent_name,
                    "status": a.status,
                    "thought": a.current_thought,
                    "action": a.current_action,
                    "observation": a.last_observation,
                }
                for a in state.agents
            ],
        }


# Global orchestrator singleton
_orchestrator: Orchestrator | None = None


def get_orchestrator() -> Orchestrator:
    """Get the global orchestrator singleton."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = Orchestrator()
    return _orchestrator
