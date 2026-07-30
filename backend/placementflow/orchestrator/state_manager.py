"""State Manager — Global state tracking for the orchestrator.

Maintains the current state of the agentic loop including which agents
are running, what iteration we're on, and real-time status for the frontend.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from placementflow.models import AgentState, OrchestratorState

logger = logging.getLogger(__name__)


class StateManager:
    """Manages the global orchestrator state and broadcasts updates."""

    def __init__(self):
        self._state = OrchestratorState()
        self._agent_states: dict[str, AgentState] = {}
        self._listeners: list[Callable] = []
        self._lock = asyncio.Lock()

    @property
    def state(self) -> OrchestratorState:
        """Get the current orchestrator state."""
        self._state.agents = list(self._agent_states.values())
        return self._state

    def add_listener(self, callback: Callable) -> None:
        """Add a state change listener (for WebSocket broadcast)."""
        self._listeners.append(callback)

    def remove_listener(self, callback: Callable) -> None:
        """Remove a state change listener."""
        if callback in self._listeners:
            self._listeners.remove(callback)

    async def _notify(self) -> None:
        """Notify all listeners of state change."""
        state = self.state
        for listener in self._listeners:
            try:
                if asyncio.iscoroutinefunction(listener):
                    await listener(state)
                else:
                    listener(state)
            except Exception as e:
                logger.error("State listener error: %s", e)

    async def set_running(self, goal_id: str, max_iterations: int = 100) -> None:
        """Mark the orchestrator as running."""
        async with self._lock:
            self._state.is_running = True
            self._state.current_goal_id = goal_id
            self._state.max_iterations = max_iterations
            self._state.iteration = 0
            self._state.started_at = datetime.now(timezone.utc).isoformat()
            await self._notify()

    async def set_stopped(self) -> None:
        """Mark the orchestrator as stopped."""
        async with self._lock:
            self._state.is_running = False
            self._state.current_agent = None
            # Reset all agent states
            for name in self._agent_states:
                self._agent_states[name].status = "idle"
            await self._notify()

    async def set_iteration(self, iteration: int) -> None:
        """Update the current iteration."""
        async with self._lock:
            self._state.iteration = iteration
            await self._notify()

    async def set_current_agent(self, agent_name: str | None) -> None:
        """Set which agent is currently running."""
        async with self._lock:
            self._state.current_agent = agent_name
            await self._notify()

    async def set_last_decision(self, decision: str) -> None:
        """Record the orchestrator's last decision."""
        async with self._lock:
            self._state.last_decision = decision
            await self._notify()

    async def update_agent_state(
        self,
        agent_name: str,
        status: str = "idle",
        thought: str | None = None,
        action: str | None = None,
        observation: str | None = None,
        iteration: int = 0,
        goal_id: str | None = None,
    ) -> None:
        """Update a specific agent's state."""
        async with self._lock:
            if agent_name not in self._agent_states:
                self._agent_states[agent_name] = AgentState(agent_name=agent_name)

            state = self._agent_states[agent_name]
            state.status = status
            if thought is not None:
                state.current_thought = thought
            if action is not None:
                state.current_action = action
            if observation is not None:
                state.last_observation = observation
            state.iteration = iteration
            if goal_id:
                state.goal_id = goal_id
            if status == "thinking":
                state.started_at = datetime.now(timezone.utc).isoformat()

            await self._notify()

    def get_agent_state(self, agent_name: str) -> AgentState | None:
        """Get a specific agent's state."""
        return self._agent_states.get(agent_name)

    def get_all_agent_states(self) -> list[AgentState]:
        """Get all agent states."""
        return list(self._agent_states.values())


# Global state manager singleton
_state_manager: StateManager | None = None


def get_state_manager() -> StateManager:
    """Get the global state manager."""
    global _state_manager
    if _state_manager is None:
        _state_manager = StateManager()
    return _state_manager
