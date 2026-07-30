"""Job-related API endpoints."""

from __future__ import annotations

import asyncio
import hashlib
import logging
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from fastapi.responses import JSONResponse

from jobautopilot.api.schemas import (
    CoverResponse,
    JobListResponse,
    JobResponse,
    SearchRequest,
    SearchResponse,
    TailorResponse,
)

log = logging.getLogger(__name__)
router = APIRouter()


def _job_id(url: str) -> str:
    """Generate a short deterministic ID from a URL."""
    return hashlib.md5(url.encode()).hexdigest()[:12]


def _compute_match(title: str, description: str, keywords: list[str]) -> tuple[float, list[str]]:
    """Compute keyword match score for a job against target keywords.
    
    Returns (match_score 0-100, list of matched keywords).
    """
    if not keywords:
        return 0.0, []

    text = f"{title} {description}".lower()
    matched = []
    for kw in keywords:
        if kw.lower() in text:
            matched.append(kw)

    if not matched:
        return 0.0, []

    # Score: percentage of keywords matched, weighted
    score = min(100.0, (len(matched) / len(keywords)) * 100)
    return round(score, 1), matched


def _load_target_keywords() -> list[str]:
    """Load target keywords from profile."""
    try:
        from jobautopilot.config import load_env, load_profile
        load_env()
        profile = load_profile()
        keywords = profile.get("target_keywords", [])
        # Also include target_role from experience if present
        target_role = profile.get("experience", {}).get("target_role", "")
        if target_role and target_role not in keywords:
            keywords.append(target_role)
        return keywords
    except Exception:
        return []


def _row_to_job(row: dict, keywords: list[str] | None = None) -> JobResponse:
    """Convert a database row dict to a JobResponse."""
    url = row.get("url", "")
    job_id = _job_id(url) if url else ""

    # Derive status from fields
    status = "pending"
    if row.get("applied_at"):
        status = "applied"
    elif row.get("apply_error"):
        status = "failed"
    elif row.get("tailored_resume_path"):
        status = "queued"
    elif row.get("fit_score") is not None:
        status = "scored"

    # Extract company from title (common pattern: "Title at Company")
    title = row.get("title") or ""
    company = ""
    if " at " in title:
        parts = title.rsplit(" at ", 1)
        title = parts[0].strip()
        company = parts[1].strip()

    # Read tailored resume content if path exists
    tailored_resume = None
    if row.get("tailored_resume_path"):
        try:
            from pathlib import Path

            p = Path(row["tailored_resume_path"])
            if p.exists():
                tailored_resume = p.read_text(encoding="utf-8")
        except Exception:
            pass

    # Read cover letter content if path exists
    cover_letter = None
    if row.get("cover_letter_path"):
        try:
            from pathlib import Path

            p = Path(row["cover_letter_path"])
            if p.exists():
                cover_letter = p.read_text(encoding="utf-8")
        except Exception:
            pass

    # Compute keyword match
    match_score = 0.0
    matched_keywords: list[str] = []
    if keywords:
        desc = row.get("full_description") or row.get("description") or ""
        match_score, matched_keywords = _compute_match(title, desc, keywords)

    return JobResponse(
        id=job_id,
        title=title,
        company=company or row.get("site", ""),
        location=row.get("location"),
        score=float(row["fit_score"]) if row.get("fit_score") is not None else None,
        status=status,
        url=url,
        date_found=row.get("discovered_at"),
        site=row.get("site"),
        salary=row.get("salary"),
        tailored_resume=tailored_resume,
        cover_letter=cover_letter,
        full_description=row.get("full_description"),
        application_url=row.get("application_url"),
        match_score=match_score,
        matched_keywords=matched_keywords,
    )


# In-memory lookup cache: job_id -> url
_url_cache: dict[str, str] = {}


def _cache_job(url: str) -> str:
    """Cache and return job ID for a URL."""
    jid = _job_id(url)
    _url_cache[jid] = url
    return jid


def _resolve_url(job_id: str) -> str:
    """Resolve job_id (MD5 hash) back to URL via cache or DB lookup."""
    if job_id in _url_cache:
        return _url_cache[job_id]
    # Try DB lookup - search for URLs whose hash matches
    try:
        from jobautopilot.database import get_connection

        conn = get_connection()
        # Get all URLs and check hashes (necessary since we can't reverse MD5)
        rows = conn.execute("SELECT url FROM jobs").fetchall()
        for row in rows:
            url = row[0]
            if _job_id(url) == job_id:
                _url_cache[job_id] = url
                return url
    except Exception:
        pass
    return ""


@router.get("/jobs", response_model=JobListResponse)
async def list_jobs(
    status: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """List discovered jobs with optional status filtering."""
    try:
        from jobautopilot.config import load_env
        from jobautopilot.database import get_connection, get_stats

        load_env()
        conn = get_connection()

        # Load target keywords for matching
        keywords = _load_target_keywords()

        # Build query based on status filter
        if status == "applied":
            where = "applied_at IS NOT NULL"
        elif status == "failed":
            where = "apply_status = 'failed' OR apply_error IS NOT NULL"
        elif status == "scored":
            where = "fit_score IS NOT NULL AND tailored_resume_path IS NULL"
        elif status == "queued":
            where = "tailored_resume_path IS NOT NULL AND applied_at IS NULL"
        else:
            # "all", "pending", or None
            where = "1=1"

        query = f"SELECT * FROM jobs WHERE {where} ORDER BY fit_score DESC NULLS LAST, discovered_at DESC LIMIT ? OFFSET ?"
        rows = conn.execute(query, (limit, offset)).fetchall()

        # Cache all job URLs for this thread so _resolve_url works for other endpoints
        all_urls = conn.execute("SELECT url FROM jobs").fetchall()
        for r in all_urls:
            url = r[0]
            if url:
                _cache_job(url)

        jobs = []
        for row in rows:
            row_dict = dict(row)
            jid = _cache_job(row_dict.get("url", ""))
            job = _row_to_job(row_dict, keywords=keywords)
            job.id = jid
            jobs.append(job)

        stats = get_stats(conn)
        return JobListResponse(
            jobs=jobs,
            total=stats.get("total", 0),
            pending=stats.get("unscored", 0) + stats.get("pending_detail", 0),
            applied=stats.get("applied", 0),
            failed=stats.get("apply_errors", 0),
            queued=stats.get("ready_to_apply", 0),
        )
    except Exception as e:
        log.exception("Error listing jobs")
        return JobListResponse(
            jobs=[],
            total=0,
            pending=0,
            applied=0,
            failed=0,
            queued=0,
        )


@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job(job_id: str):
    """Get a single job by ID."""
    try:
        from jobautopilot.config import load_env
        from jobautopilot.database import get_connection

        load_env()
        conn = get_connection()
        keywords = _load_target_keywords()

        # Resolve URL from cache or DB
        target_url = _resolve_url(job_id)
        if not target_url:
            raise HTTPException(status_code=404, detail="Job not found")

        row = conn.execute("SELECT * FROM jobs WHERE url = ?", (target_url,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Job not found")

        row_dict = dict(row)
        job = _row_to_job(row_dict, keywords=keywords)
        job.id = job_id
        return job
    except HTTPException:
        raise
    except Exception as e:
        log.exception("Error getting job")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=dict)
async def get_stats():
    """Get pipeline statistics."""
    try:
        from jobautopilot.config import load_env
        from jobautopilot.database import get_connection, get_stats

        load_env()
        conn = get_connection()
        stats = get_stats(conn)

        # Compute average score
        row = conn.execute(
            "SELECT AVG(fit_score) FROM jobs WHERE fit_score IS NOT NULL"
        ).fetchone()
        avg_score = round(float(row[0]), 1) if row and row[0] else 0.0

        return {
            "total": stats.get("total", 0),
            "pending": stats.get("unscored", 0) + stats.get("pending_detail", 0),
            "applied": stats.get("applied", 0),
            "failed": stats.get("apply_errors", 0),
            "queued": stats.get("ready_to_apply", 0),
            "avg_score": avg_score,
            "by_site": [
                {"site": s, "count": c} for s, c in stats.get("by_site", [])
            ],
            "score_distribution": [
                {"score": s, "count": c} for s, c in stats.get("score_distribution", [])
            ],
        }
    except Exception as e:
        log.exception("Error getting stats")
        return {
            "total": 0,
            "pending": 0,
            "applied": 0,
            "failed": 0,
            "queued": 0,
            "avg_score": 0.0,
            "by_site": [],
            "score_distribution": [],
        }


@router.post("/jobs/search", response_model=SearchResponse)
async def search_jobs(req: SearchRequest, background_tasks: BackgroundTasks):
    """Trigger job discovery in the background."""
    from jobautopilot.config import load_env

    load_env()

    def _run_search():
        try:
            from jobautopilot.discovery.jobspy import search_jobs as js_search

            for site in req.sites:
                js_search(
                    query=req.keywords,
                    location=req.location,
                    sites=[site],
                    results_per_site=req.limit // max(len(req.sites), 1),
                )
        except Exception as e:
            log.exception("Background search failed: %s", e)

    background_tasks.add_task(_run_search)

    return SearchResponse(
        message="Search started! Jobs will appear in the Jobs page within a minute.",
        keywords=req.keywords,
        location=req.location,
    )


@router.post("/jobs/{job_id}/apply")
async def apply_to_job(job_id: str):
    """Open the application URL for a job.

    Opens the job's application URL in the browser so the user can apply.
    This is free and doesn't require any external tools.
    """
    try:
        from jobautopilot.config import load_env
        from jobautopilot.database import get_connection

        load_env()
        conn = get_connection()

        # Find the job by URL hash
        target_url = _resolve_url(job_id)
        if not target_url:
            return JSONResponse(
                status_code=404,
                content={"success": False, "message": "Job not found"},
            )

        row = conn.execute("SELECT * FROM jobs WHERE url = ?", (target_url,)).fetchone()
        if not row:
            return JSONResponse(
                status_code=404,
                content={"success": False, "message": "Job not found"},
            )

        target_row = dict(row)

        # Check if already applied
        if target_row.get("applied_at"):
            return JSONResponse(
                status_code=400,
                content={"success": False, "message": "Already applied to this job."},
            )

        # Check if already in progress
        if target_row.get("apply_status") == "in_progress":
            return JSONResponse(
                status_code=400,
                content={"success": False, "message": "Apply already in progress for this job."},
            )

        # Get the application URL (prefer application_url, fall back to job url)
        apply_url = target_row.get("application_url") or target_url
        if not apply_url:
            return JSONResponse(
                status_code=400,
                content={"success": False, "message": "No application URL available for this job."},
            )

        # Open the URL in the default browser
        import webbrowser
        webbrowser.open(apply_url)

        # Mark as opened (user will apply manually)
        conn.execute(
            "UPDATE jobs SET apply_status = 'opened', applied_at = datetime('now') WHERE url = ?",
            (target_url,),
        )
        conn.commit()

        return {
            "success": True,
            "message": f"Opened application URL in your browser. Apply at: {apply_url[:80]}...",
            "apply_url": apply_url,
        }
    except Exception as e:
        log.exception("Error opening job application")
        return JSONResponse(
            status_code=500, content={"success": False, "message": str(e)}
        )


@router.post("/jobs/{job_id}/score")
async def score_job(job_id: str):
    """Score a single job against the user's resume."""
    try:
        from jobautopilot.config import RESUME_PATH, load_env, load_profile
        from jobautopilot.database import get_connection

        load_env()
        conn = get_connection()

        # Find job by URL hash
        target_url = _resolve_url(job_id)
        if not target_url:
            return JSONResponse(status_code=404, content={"error": "Job not found"})

        row = conn.execute("SELECT * FROM jobs WHERE url = ?", (target_url,)).fetchone()
        if not row:
            return JSONResponse(status_code=404, content={"error": "Job not found"})

        target_row = dict(row)

        resume_text = RESUME_PATH.read_text(encoding="utf-8") if RESUME_PATH.exists() else ""

        def _score():
            from jobautopilot.scoring.scorer import score_job as _score_job

            return _score_job(resume_text, target_row)

        result = await asyncio.to_thread(_score)

        # Update DB
        conn.execute(
            "UPDATE jobs SET fit_score = ?, score_reasoning = ?, scored_at = datetime('now') WHERE url = ?",
            (result.get("score", 0), result.get("reasoning", ""), target_url),
        )
        conn.commit()

        job = _row_to_job(target_row)
        job.id = job_id
        job.score = float(result.get("score", 0))
        return job
    except Exception as e:
        log.exception("Error scoring job")
        return JSONResponse(status_code=500, content={"error": str(e)})


@router.post("/jobs/{job_id}/tailor", response_model=TailorResponse)
async def tailor_job(job_id: str):
    """Generate a tailored resume for a specific job."""
    try:
        from jobautopilot.config import RESUME_PATH, TAILORED_DIR, load_env, load_profile
        from jobautopilot.database import get_connection

        load_env()
        conn = get_connection()

        # Find job by URL hash
        target_url = _resolve_url(job_id)
        if not target_url:
            return JSONResponse(status_code=404, content={"error": "Job not found"})

        row = conn.execute("SELECT * FROM jobs WHERE url = ?", (target_url,)).fetchone()
        if not row:
            return JSONResponse(status_code=404, content={"error": "Job not found"})

        target_row = dict(row)

        # Check that the job has a description to tailor against
        job_desc = target_row.get("full_description") or target_row.get("description") or ""
        if not job_desc.strip():
            return JSONResponse(
                status_code=400,
                content={"error": "Job has no description yet. Wait for enrichment to complete or try again later."},
            )

        # Load resume - fall back to empty string if not found
        resume_text = ""
        if RESUME_PATH.exists():
            resume_text = RESUME_PATH.read_text(encoding="utf-8")
        else:
            log.warning("resume.txt not found at %s — using empty base resume", RESUME_PATH)

        profile = load_profile()

        # Check that profile has essential data
        if not profile.get("skills_boundary"):
            return JSONResponse(
                status_code=400,
                content={"error": "Profile is missing 'skills_boundary'. Please fill in your skills in the Profile page first."},
            )

        def _tailor():
            from jobautopilot.scoring.tailor import tailor_resume

            return tailor_resume(resume_text, target_row, profile)

        result = await asyncio.to_thread(_tailor)
        tailored_text = result[0] if isinstance(result, tuple) else str(result)

        # Update DB with path
        out_path = TAILORED_DIR / f"job_{job_id}_tailored.txt"
        out_path.write_text(tailored_text, encoding="utf-8")

        conn.execute(
            "UPDATE jobs SET tailored_resume_path = ?, tailored_at = datetime('now') WHERE url = ?",
            (str(out_path), target_url),
        )
        conn.commit()

        return TailorResponse(tailored_resume=tailored_text)
    except Exception as e:
        log.exception("Error tailoring resume")
        return JSONResponse(status_code=500, content={"error": str(e)})


@router.post("/jobs/{job_id}/cover", response_model=CoverResponse)
async def cover_job(job_id: str):
    """Generate a cover letter for a specific job."""
    try:
        from jobautopilot.config import RESUME_PATH, load_env, load_profile
        from jobautopilot.database import get_connection

        load_env()
        conn = get_connection()

        # Find job by URL hash
        target_url = _resolve_url(job_id)
        if not target_url:
            return JSONResponse(status_code=404, content={"error": "Job not found"})

        row = conn.execute("SELECT * FROM jobs WHERE url = ?", (target_url,)).fetchone()
        if not row:
            return JSONResponse(status_code=404, content={"error": "Job not found"})

        target_row = dict(row)

        resume_text = RESUME_PATH.read_text(encoding="utf-8") if RESUME_PATH.exists() else ""
        profile = load_profile()

        def _cover():
            from jobautopilot.scoring.cover_letter import generate_cover_letter

            return generate_cover_letter(resume_text, target_row, profile)

        cover_text = await asyncio.to_thread(_cover)

        # Save cover letter
        from jobautopilot.config import COVER_LETTER_DIR

        out_path = COVER_LETTER_DIR / f"job_{job_id}_cover.txt"
        out_path.write_text(cover_text, encoding="utf-8")

        conn.execute(
            "UPDATE jobs SET cover_letter_path = ?, cover_letter_at = datetime('now') WHERE url = ?",
            (str(out_path), target_url),
        )
        conn.commit()

        return CoverResponse(cover_letter=cover_text)
    except Exception as e:
        log.exception("Error generating cover letter")
        return JSONResponse(status_code=500, content={"error": str(e)})


@router.get("/jobs/{job_id}/resume")
async def get_resume(job_id: str):
    """Get the tailored resume for a job."""
    try:
        from jobautopilot.config import load_env
        from jobautopilot.database import get_connection

        load_env()
        conn = get_connection()

        target_url = _resolve_url(job_id)
        if not target_url:
            return JSONResponse(
                status_code=404, content={"error": "Job not found"}
            )

        row = conn.execute("SELECT * FROM jobs WHERE url = ?", (target_url,)).fetchone()
        if not row:
            return JSONResponse(
                status_code=404, content={"error": "Job not found"}
            )

        row_dict = dict(row)
        if row_dict.get("tailored_resume_path"):
            from pathlib import Path

            p = Path(row_dict["tailored_resume_path"])
            if p.exists():
                return {
                    "job_id": job_id,
                    "tailored_resume": p.read_text(encoding="utf-8"),
                }
        return {
            "job_id": job_id,
            "tailored_resume": "Not yet generated. Click 'Tailor' to generate.",
        }
    except Exception as e:
        log.exception("Error getting resume")
        return JSONResponse(status_code=500, content={"error": str(e)})
