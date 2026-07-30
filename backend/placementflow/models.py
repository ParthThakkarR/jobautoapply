"""Pydantic models for PlacementFlow API requests and responses.

All DTOs (Data Transfer Objects) are defined here. Database row dicts
are converted to these models before being returned to the frontend.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
import uuid


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class GoalStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    ACHIEVED = "achieved"
    FAILED = "failed"


class JobStatus(str, Enum):
    DISCOVERED = "discovered"
    MATCHED = "matched"
    TAILORED = "tailored"
    APPLIED = "applied"
    REJECTED = "rejected"
    INTERVIEW = "interview"
    OFFER = "offer"


class ApplicationStatus(str, Enum):
    PENDING = "pending"
    READY_TO_APPLY = "ready_to_apply"
    SUBMITTED = "submitted"
    VIEWED = "viewed"
    REJECTED = "rejected"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    OFFER = "offer"


class AgentName(str, Enum):
    RESUME = "resume_agent"
    SEARCH = "search_agent"
    MATCHING = "matching_agent"
    TAILORING = "tailoring_agent"
    INTERVIEW = "interview_agent"
    FOLLOWUP = "followup_agent"
    SUBMISSION = "submission_agent"


class RemotePreference(str, Enum):
    REMOTE = "remote"
    HYBRID = "hybrid"
    ONSITE = "onsite"
    ANY = "any"


# ---------------------------------------------------------------------------
# Student
# ---------------------------------------------------------------------------

class StudentCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=200)
    email: str = Field(..., min_length=5, max_length=200)
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None


class StudentResponse(BaseModel):
    id: str
    full_name: str
    email: str
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    resume_text: Optional[str] = None
    resume_path: Optional[str] = None
    skills: list[str] = []
    experience_years: int = 0
    education: Optional[dict] = None
    preferences: Optional[dict] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# ---------------------------------------------------------------------------
# Goal
# ---------------------------------------------------------------------------

class GoalCreate(BaseModel):
    student_id: str
    description: str = Field(..., min_length=5, max_length=1000)
    target_role: Optional[str] = None
    target_companies: list[str] = []
    tech_stack: list[str] = []
    min_salary: Optional[int] = None
    max_salary: Optional[int] = None
    location_preference: Optional[str] = None
    remote_preference: RemotePreference = RemotePreference.ANY
    target_date: Optional[str] = None
    max_loops: int = Field(default=100, ge=1, le=500)


class GoalResponse(BaseModel):
    id: str
    student_id: str
    description: str
    target_role: Optional[str] = None
    target_companies: list[str] = []
    tech_stack: list[str] = []
    min_salary: Optional[int] = None
    max_salary: Optional[int] = None
    location_preference: Optional[str] = None
    remote_preference: str = "any"
    status: str = "active"
    target_date: Optional[str] = None
    loop_count: int = 0
    max_loops: int = 100
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    # Computed stats
    total_jobs_found: int = 0
    total_applications: int = 0
    total_interviews: int = 0
    total_offers: int = 0


class GoalUpdate(BaseModel):
    description: Optional[str] = None
    target_role: Optional[str] = None
    target_companies: Optional[list[str]] = None
    tech_stack: Optional[list[str]] = None
    min_salary: Optional[int] = None
    max_salary: Optional[int] = None
    location_preference: Optional[str] = None
    remote_preference: Optional[RemotePreference] = None
    status: Optional[GoalStatus] = None
    max_loops: Optional[int] = None


# ---------------------------------------------------------------------------
# Job
# ---------------------------------------------------------------------------

class JobResponse(BaseModel):
    id: str
    goal_id: str
    title: str
    company: str
    description: Optional[str] = None
    url: str
    source: Optional[str] = None
    location: Optional[str] = None
    salary_range: Optional[str] = None
    tech_stack: list[str] = []
    job_type: Optional[str] = None
    remote_type: Optional[str] = None
    match_score: Optional[float] = None
    gap_analysis: Optional[str] = None
    status: str = "discovered"
    discovered_at: Optional[str] = None


# ---------------------------------------------------------------------------
# Application
# ---------------------------------------------------------------------------

class ApplicationCreate(BaseModel):
    job_id: str
    goal_id: str
    student_id: str
    tailored_resume: Optional[str] = None
    cover_letter: Optional[str] = None


class ApplicationResponse(BaseModel):
    id: str
    job_id: str
    goal_id: str
    student_id: str
    tailored_resume: Optional[str] = None
    cover_letter: Optional[str] = None
    linkedin_note: Optional[str] = None
    submission_date: Optional[str] = None
    status: str = "pending"
    follow_up_count: int = 0
    last_follow_up: Optional[str] = None
    interview_date: Optional[str] = None
    interview_notes: Optional[str] = None
    offer_amount: Optional[float] = None
    offer_date: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    # Joined fields
    job_title: Optional[str] = None
    company: Optional[str] = None
    match_score: Optional[float] = None


class ApplicationUpdate(BaseModel):
    status: Optional[ApplicationStatus] = None
    interview_date: Optional[str] = None
    interview_notes: Optional[str] = None
    offer_amount: Optional[float] = None
    notes: Optional[str] = None


# ---------------------------------------------------------------------------
# Agent Logs
# ---------------------------------------------------------------------------

class AgentLogResponse(BaseModel):
    id: str
    goal_id: str
    iteration: int
    agent_name: str
    action: str
    thought: Optional[str] = None
    observation: Optional[str] = None
    duration_ms: Optional[int] = None
    status: str = "success"
    error_message: Optional[str] = None
    created_at: Optional[str] = None


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

class DashboardStats(BaseModel):
    total_students: int = 0
    active_goals: int = 0
    total_jobs_found: int = 0
    total_applications: int = 0
    total_interviews: int = 0
    total_offers: int = 0
    avg_match_score: float = 0.0
    applications_this_week: int = 0
    response_rate: float = 0.0
    active_agents: list[str] = []
    recent_logs: list[AgentLogResponse] = []


# ---------------------------------------------------------------------------
# Agent State (for real-time updates)
# ---------------------------------------------------------------------------

class AgentState(BaseModel):
    agent_name: str
    status: str = "idle"  # idle, thinking, acting, observing, error
    current_thought: Optional[str] = None
    current_action: Optional[str] = None
    last_observation: Optional[str] = None
    iteration: int = 0
    started_at: Optional[str] = None
    goal_id: Optional[str] = None


class OrchestratorState(BaseModel):
    is_running: bool = False
    current_goal_id: Optional[str] = None
    current_agent: Optional[str] = None
    iteration: int = 0
    max_iterations: int = 100
    agents: list[AgentState] = []
    last_decision: Optional[str] = None
    started_at: Optional[str] = None


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------

class ChatMessage(BaseModel):
    role: str = "user"  # user | assistant | system
    content: str
    agent_name: Optional[str] = None
    timestamp: Optional[str] = None


class ChatRequest(BaseModel):
    message: str
    goal_id: Optional[str] = None


class ChatResponse(BaseModel):
    reply: str
    agent_name: str = "orchestrator"
    suggested_actions: list[str] = []


# ---------------------------------------------------------------------------
# Resume
# ---------------------------------------------------------------------------

class ResumeAnalysis(BaseModel):
    skills_extracted: list[str] = []
    experience_years: int = 0
    education: Optional[dict] = None
    strengths: list[str] = []
    weaknesses: list[str] = []
    suggestions: list[str] = []
    ats_score: float = 0.0
    summary: str = ""


class ResumeSuggestion(BaseModel):
    section: str
    original: str
    suggested: str
    reason: str
    priority: str = "medium"  # low, medium, high
