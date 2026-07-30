"""Pydantic models for the jobautoapply REST API."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class JobResponse(BaseModel):
    id: str
    title: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    score: Optional[float] = None
    status: str = "pending"
    url: Optional[str] = None
    date_found: Optional[str] = None
    site: Optional[str] = None
    salary: Optional[str] = None
    tailored_resume: Optional[str] = None
    cover_letter: Optional[str] = None
    full_description: Optional[str] = None
    application_url: Optional[str] = None
    match_score: Optional[float] = None
    matched_keywords: Optional[list[str]] = None


class JobListResponse(BaseModel):
    jobs: list[JobResponse]
    total: int
    pending: int
    applied: int
    failed: int
    queued: int


class StatsResponse(BaseModel):
    total: int = 0
    pending: int = 0
    applied: int = 0
    failed: int = 0
    queued: int = 0
    avg_score: float = 0.0
    by_site: list[dict] = []
    score_distribution: list[dict] = []


class SearchRequest(BaseModel):
    keywords: str
    location: str = "Remote"
    sites: list[str] = ["indeed", "linkedin"]
    limit: int = 50


class SearchResponse(BaseModel):
    message: str
    keywords: str
    location: str


class PipelineRunRequest(BaseModel):
    stages: list[str] = ["discover", "enrich", "score", "tailor", "cover"]
    min_score: int = 7


class PipelineStatusResponse(BaseModel):
    running: bool = False
    stage: str = "idle"
    progress: int = 0
    message: str = "Ready"


class ProfileResponse(BaseModel):
    personal: Optional[dict] = None
    work_authorization: Optional[dict] = None
    availability: Optional[dict] = None
    compensation: Optional[dict] = None
    experience: Optional[dict] = None
    target_keywords: Optional[list[str]] = None
    skills_boundary: Optional[dict] = None
    resume_facts: Optional[dict] = None
    eeo_voluntary: Optional[dict] = None
    education: Optional[list[dict]] = None
    projects: Optional[list[dict]] = None
    internships: Optional[list[dict]] = None
    achievements: Optional[list[str]] = None
    certifications: Optional[list[str]] = None
    job_preferences: Optional[dict] = None


class ProfileUpdateRequest(BaseModel):
    personal: Optional[dict] = None
    work_authorization: Optional[dict] = None
    availability: Optional[dict] = None
    compensation: Optional[dict] = None
    experience: Optional[dict] = None
    target_keywords: Optional[list[str]] = None
    skills_boundary: Optional[dict] = None
    resume_facts: Optional[dict] = None
    eeo_voluntary: Optional[dict] = None
    education: Optional[list[dict]] = None
    projects: Optional[list[dict]] = None
    internships: Optional[list[dict]] = None
    achievements: Optional[list[str]] = None
    certifications: Optional[list[str]] = None
    job_preferences: Optional[dict] = None


class ApplyRequest(BaseModel):
    success: bool = True
    message: str = ""


class TailorResponse(BaseModel):
    tailored_resume: str = ""


class CoverResponse(BaseModel):
    cover_letter: str = ""


class HealthResponse(BaseModel):
    status: str = "ok"
    app: str = "jobautoapply"
    version: str = "1.0.0"
