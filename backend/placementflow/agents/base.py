"""Base agent class implementing the ReAct (Reason + Act) pattern.

Every agent follows the same cycle:
  1. THINK  — Use LLM to reason about what to do
  2. ACT    — Execute the decided action
  3. OBSERVE — Collect and process the result

The base class provides the skeleton; subclasses implement the actual
think/act/observe logic for their specific domain.
"""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

from placementflow.services.llm_client import get_llm_client, LLMClient

logger = logging.getLogger(__name__)


@dataclass
class AgentContext:
    """Shared context passed to agents during execution.

    Contains everything an agent needs to make decisions and take actions.
    """
    goal_id: str
    student_id: str
    goal_description: str = ""
    target_role: str = ""
    tech_stack: list[str] = field(default_factory=list)
    location_preference: str = ""
    remote_preference: str = "any"
    resume_text: str = ""
    skills: list[str] = field(default_factory=list)
    experience_years: int = 0

    # State tracking
    jobs_found: int = 0
    jobs_matched: int = 0
    applications_submitted: int = 0
    interviews_scheduled: int = 0
    offers_received: int = 0
    iteration: int = 0

    # Extra data passed between agents
    extra: dict = field(default_factory=dict)


@dataclass
class AgentResult:
    """Result of a single agent execution cycle."""
    agent_name: str
    action: str
    thought: str = ""
    observation: str = ""
    success: bool = True
    error: str = ""
    duration_ms: int = 0
    data: dict = field(default_factory=dict)

    # State changes
    jobs_added: int = 0
    jobs_matched: int = 0
    applications_created: int = 0


class BaseAgent(ABC):
    """Abstract base class for all PlacementFlow agents.

    Subclasses must implement:
      - name: Property returning the agent's identifier
      - think(): Decide what action to take
      - act(): Execute the action
      - observe(): Process the result

    The run() method orchestrates the full cycle.
    """

    def __init__(self):
        self._llm: LLMClient = get_llm_client()
        self._logger = logging.getLogger(f"agent.{self.name}")

    @property
    @abstractmethod
    def name(self) -> str:
        """Agent identifier (e.g., 'resume_agent')."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description of what this agent does."""
        ...

    @abstractmethod
    async def think(self, context: AgentContext) -> str:
        """Reason about what action to take.

        Returns:
            A string describing the planned action.
        """
        ...

    @abstractmethod
    async def act(self, context: AgentContext, plan: str) -> dict:
        """Execute the planned action.

        Args:
            context: Current state and parameters.
            plan: The action plan from think().

        Returns:
            Dict with action results (agent-specific).
        """
        ...

    @abstractmethod
    async def observe(self, context: AgentContext, action_result: dict) -> str:
        """Process and summarize the action result.

        Args:
            context: Current state.
            action_result: Raw result from act().

        Returns:
            Human-readable observation string.
        """
        ...

    async def should_run(self, context: AgentContext) -> bool:
        """Check if this agent should run given the current context.

        Override in subclasses to add preconditions.
        Default: always run.
        """
        return True

    async def run(self, context: AgentContext) -> AgentResult:
        """Execute the full think → act → observe cycle.

        Returns:
            AgentResult with the outcome of the cycle.
        """
        start = time.time()
        result = AgentResult(agent_name=self.name, action="")

        try:
            # Check preconditions
            if not await self.should_run(context):
                result.action = "skipped"
                result.observation = f"{self.name} skipped (preconditions not met)"
                result.success = True
                return result

            # THINK
            self._logger.info("🧠 Thinking...")
            plan = await self.think(context)
            result.thought = plan
            self._logger.info("💭 Plan: %s", plan[:100])

            # ACT
            self._logger.info("⚡ Acting: %s", plan[:50])
            action_data = await self.act(context, plan)
            result.action = plan
            result.data = action_data or {}

            # OBSERVE
            self._logger.info("👁️ Observing...")
            observation = await self.observe(context, action_data)
            result.observation = observation
            self._logger.info("📋 Observation: %s", observation[:100])

            result.success = True

        except Exception as e:
            self._logger.error("❌ Agent error: %s", e, exc_info=True)
            result.success = False
            result.error = str(e)
            result.observation = f"Error: {e}"

        finally:
            result.duration_ms = int((time.time() - start) * 1000)

        return result
