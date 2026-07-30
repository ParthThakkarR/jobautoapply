"""Agents API — Monitor agent status and view logs."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from placementflow import database as db
from placementflow.models import AgentLogResponse, ChatRequest, ChatResponse
from placementflow.orchestrator.state_manager import get_state_manager
from placementflow.orchestrator.orchestrator import get_orchestrator
from placementflow.services.llm_client import llm_call

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.get("/status")
async def get_all_agent_status():
    """Get the current status of all agents."""
    state_manager = get_state_manager()
    state = state_manager.state
    return {
        "is_running": state.is_running,
        "current_goal_id": state.current_goal_id,
        "current_agent": state.current_agent,
        "iteration": state.iteration,
        "last_decision": state.last_decision,
        "agents": [
            {
                "agent_name": a.agent_name,
                "status": a.status,
                "current_thought": a.current_thought,
                "current_action": a.current_action,
                "last_observation": a.last_observation,
                "iteration": a.iteration,
                "goal_id": a.goal_id,
            }
            for a in state.agents
        ],
    }


@router.get("/logs/{goal_id}", response_model=list[AgentLogResponse])
async def get_agent_logs(goal_id: str, limit: int = 50, agent_name: str | None = None):
    """Get agent execution logs for a goal."""
    logs = await db.list_agent_logs(goal_id, limit=limit, agent_name=agent_name)
    return [AgentLogResponse(**log) for log in logs]


@router.get("/info")
async def get_agent_info():
    """Get information about all available agents."""
    orchestrator = get_orchestrator()
    return {
        "agents": [
            {
                "name": agent.name,
                "description": agent.description,
            }
            for agent in orchestrator.agents.values()
        ]
    }


@router.post("/chat", response_model=ChatResponse)
async def chat_with_agent(request: ChatRequest):
    """Chat with the AI about the placement process."""
    system_prompt = """You are PlacementFlow AI assistant. You help students with their
job placement journey. You can explain what the agents are doing, suggest
strategies, answer questions about the job search process, and provide
career advice. Be helpful, encouraging, and specific."""

    context_parts = [f"Student message: {request.message}"]

    if request.goal_id:
        goal = await db.get_goal(request.goal_id)
        if goal:
            context_parts.append(f"Active goal: {goal.get('description', '')}")
            context_parts.append(f"Target role: {goal.get('target_role', '')}")
            context_parts.append(f"Jobs found: {goal.get('total_jobs_found', 0)}")
            context_parts.append(f"Applications: {goal.get('total_applications', 0)}")

    prompt = "\n".join(context_parts)

    try:
        reply = await llm_call(prompt, system_prompt=system_prompt, temperature=0.7, max_tokens=1000)
    except Exception:
        reply = (
            "I'm having trouble connecting to the AI service right now. "
            "Please make sure your API keys are configured correctly."
        )

    return ChatResponse(
        reply=reply,
        agent_name="orchestrator",
        suggested_actions=[
            "View your applications",
            "Check agent status",
            "Start a new search",
        ],
    )
