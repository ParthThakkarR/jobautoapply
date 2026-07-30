"""Database layer for PlacementFlow.

Uses SQLite with aiosqlite for async operations. Handles schema creation,
migrations, and provides helper functions for CRUD operations.
"""

from __future__ import annotations

import json
import logging
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import aiosqlite

from placementflow.config import get_settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS students (
    id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone TEXT,
    linkedin_url TEXT,
    github_url TEXT,
    portfolio_url TEXT,
    resume_text TEXT,
    resume_path TEXT,
    skills TEXT DEFAULT '[]',
    experience_years INTEGER DEFAULT 0,
    education TEXT DEFAULT '{}',
    preferences TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS goals (
    id TEXT PRIMARY KEY,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    description TEXT NOT NULL,
    target_role TEXT,
    target_companies TEXT DEFAULT '[]',
    tech_stack TEXT DEFAULT '[]',
    min_salary INTEGER,
    max_salary INTEGER,
    location_preference TEXT,
    remote_preference TEXT DEFAULT 'any',
    status TEXT DEFAULT 'active',
    target_date TEXT,
    loop_count INTEGER DEFAULT 0,
    max_loops INTEGER DEFAULT 100,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    goal_id TEXT NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    description TEXT,
    url TEXT NOT NULL,
    source TEXT,
    location TEXT,
    salary_range TEXT,
    tech_stack TEXT DEFAULT '[]',
    job_type TEXT,
    remote_type TEXT,
    match_score REAL,
    gap_analysis TEXT,
    status TEXT DEFAULT 'discovered',
    discovered_at TEXT NOT NULL,
    UNIQUE(goal_id, url)
);

CREATE TABLE IF NOT EXISTS applications (
    id TEXT PRIMARY KEY,
    job_id TEXT NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    goal_id TEXT NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    student_id TEXT NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    tailored_resume TEXT,
    cover_letter TEXT,
    linkedin_note TEXT,
    submission_date TEXT,
    status TEXT DEFAULT 'pending',
    follow_up_count INTEGER DEFAULT 0,
    last_follow_up TEXT,
    interview_date TEXT,
    interview_notes TEXT,
    offer_amount REAL,
    offer_date TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_logs (
    id TEXT PRIMARY KEY,
    goal_id TEXT NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
    iteration INTEGER NOT NULL,
    agent_name TEXT NOT NULL,
    action TEXT NOT NULL,
    thought TEXT,
    observation TEXT,
    state_before TEXT,
    state_after TEXT,
    duration_ms INTEGER,
    status TEXT DEFAULT 'success',
    error_message TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_goals_student ON goals(student_id);
CREATE INDEX IF NOT EXISTS idx_goals_status ON goals(status);
CREATE INDEX IF NOT EXISTS idx_jobs_goal ON jobs(goal_id);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_applications_goal ON applications(goal_id);
CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status);
CREATE INDEX IF NOT EXISTS idx_agent_logs_goal ON agent_logs(goal_id);
CREATE INDEX IF NOT EXISTS idx_agent_logs_agent ON agent_logs(agent_name);
"""


# ---------------------------------------------------------------------------
# Connection management
# ---------------------------------------------------------------------------

_db_path: Path | None = None


def _get_db_path() -> Path:
    """Get the database file path."""
    global _db_path
    if _db_path is None:
        _db_path = get_settings().DB_PATH
    return _db_path


async def get_db() -> aiosqlite.Connection:
    """Get an async database connection.

    Returns a connection with row_factory set to sqlite3.Row for dict-like access.
    Caller is responsible for closing the connection.
    """
    db = await aiosqlite.connect(str(_get_db_path()))
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA journal_mode=WAL")
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def init_db() -> None:
    """Initialize the database schema. Safe to call multiple times."""
    db = await get_db()
    try:
        await db.executescript(SCHEMA_SQL)
        # Deduplicate jobs — keep only the first row per (goal_id, url)
        await db.execute("""
            DELETE FROM jobs WHERE rowid NOT IN (
                SELECT MIN(rowid) FROM jobs GROUP BY goal_id, url
            )
        """)
        await db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_jobs_dedup ON jobs(goal_id, url)")
        await db.commit()
        logger.info("Database initialized at %s", _get_db_path())
    finally:
        await db.close()


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _now() -> str:
    """ISO timestamp for current UTC time."""
    return datetime.now(timezone.utc).isoformat()


def _new_id() -> str:
    """Generate a new UUID."""
    return str(uuid.uuid4())


def _parse_json_field(value: Any, default: Any = None) -> Any:
    """Parse a JSON string field from the database."""
    if value is None:
        return default if default is not None else []
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return default if default is not None else []


def _row_to_dict(row: aiosqlite.Row | None) -> dict | None:
    """Convert a database Row to a plain dict with JSON fields parsed."""
    if row is None:
        return None
    d = dict(row)
    # Parse known JSON fields
    for field in ("skills", "tech_stack", "target_companies", "education", "preferences"):
        if field in d:
            d[field] = _parse_json_field(d[field])
    return d


# ---------------------------------------------------------------------------
# Student CRUD
# ---------------------------------------------------------------------------

async def create_student(data: dict) -> dict:
    """Create a new student record."""
    db = await get_db()
    try:
        student_id = _new_id()
        now = _now()
        await db.execute(
            """INSERT INTO students (id, full_name, email, phone, linkedin_url,
               github_url, portfolio_url, skills, experience_years, education,
               preferences, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                student_id,
                data["full_name"],
                data["email"],
                data.get("phone"),
                data.get("linkedin_url"),
                data.get("github_url"),
                data.get("portfolio_url"),
                json.dumps(data.get("skills", [])),
                data.get("experience_years", 0),
                json.dumps(data.get("education", {})),
                json.dumps(data.get("preferences", {})),
                now,
                now,
            ),
        )
        await db.commit()
        result = await get_student(student_id)
        return result if result is not None else {}
    finally:
        await db.close()


async def get_student(student_id: str) -> dict | None:
    """Get a student by ID."""
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM students WHERE id = ?", (student_id,))
        row = await cursor.fetchone()
        return _row_to_dict(row)
    finally:
        await db.close()


async def get_student_by_email(email: str) -> dict | None:
    """Get a student by email."""
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM students WHERE email = ?", (email,))
        row = await cursor.fetchone()
        return _row_to_dict(row)
    finally:
        await db.close()


async def update_student(student_id: str, data: dict) -> dict | None:
    """Update student fields. Only non-None values in data are updated."""
    db = await get_db()
    try:
        sets = []
        vals = []
        for key, val in data.items():
            if val is not None and key not in ("id", "created_at"):
                if key in ("skills", "education", "preferences"):
                    val = json.dumps(val)
                sets.append(f"{key} = ?")
                vals.append(val)
        if not sets:
            return await get_student(student_id)
        sets.append("updated_at = ?")
        vals.append(_now())
        vals.append(student_id)
        await db.execute(
            f"UPDATE students SET {', '.join(sets)} WHERE id = ?", vals
        )
        await db.commit()
        return await get_student(student_id)
    finally:
        await db.close()


async def list_students() -> list[dict]:
    """List all students."""
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM students ORDER BY created_at DESC")
        rows = await cursor.fetchall()
        return [d for r in rows if (d := _row_to_dict(r)) is not None]
    finally:
        await db.close()


# ---------------------------------------------------------------------------
# Goal CRUD
# ---------------------------------------------------------------------------

async def create_goal(data: dict) -> dict:
    """Create a new goal."""
    db = await get_db()
    try:
        goal_id = _new_id()
        now = _now()
        await db.execute(
            """INSERT INTO goals (id, student_id, description, target_role,
               target_companies, tech_stack, min_salary, max_salary,
               location_preference, remote_preference, status, target_date,
               loop_count, max_loops, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                goal_id,
                data["student_id"],
                data["description"],
                data.get("target_role"),
                json.dumps(data.get("target_companies", [])),
                json.dumps(data.get("tech_stack", [])),
                data.get("min_salary"),
                data.get("max_salary"),
                data.get("location_preference"),
                data.get("remote_preference", "any"),
                "active",
                data.get("target_date"),
                0,
                data.get("max_loops", 100),
                now,
                now,
            ),
        )
        await db.commit()
        result = await get_goal(goal_id)
        return result if result is not None else {}
    finally:
        await db.close()


async def get_goal(goal_id: str) -> dict | None:
    """Get a goal by ID with computed stats."""
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM goals WHERE id = ?", (goal_id,))
        row = await cursor.fetchone()
        if row is None:
            return None
        goal = _row_to_dict(row)
        if goal is None:
            return None

        # Compute stats
        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM jobs WHERE goal_id = ?", (goal_id,)
        )
        row = await cursor.fetchone()
        goal["total_jobs_found"] = row["cnt"] if row else 0

        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM applications WHERE goal_id = ?", (goal_id,)
        )
        row = await cursor.fetchone()
        goal["total_applications"] = row["cnt"] if row else 0

        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM applications WHERE goal_id = ? AND status = 'interview_scheduled'",
            (goal_id,),
        )
        row = await cursor.fetchone()
        goal["total_interviews"] = row["cnt"] if row else 0

        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM applications WHERE goal_id = ? AND status = 'offer'",
            (goal_id,),
        )
        row = await cursor.fetchone()
        goal["total_offers"] = row["cnt"] if row else 0

        return goal
    finally:
        await db.close()


async def update_goal(goal_id: str, data: dict) -> dict | None:
    """Update goal fields."""
    db = await get_db()
    try:
        sets = []
        vals = []
        for key, val in data.items():
            if val is not None and key not in ("id", "student_id", "created_at"):
                if key in ("target_companies", "tech_stack"):
                    val = json.dumps(val)
                sets.append(f"{key} = ?")
                vals.append(val)
        if not sets:
            return await get_goal(goal_id)
        sets.append("updated_at = ?")
        vals.append(_now())
        vals.append(goal_id)
        await db.execute(
            f"UPDATE goals SET {', '.join(sets)} WHERE id = ?", vals
        )
        await db.commit()
        return await get_goal(goal_id)
    finally:
        await db.close()


async def list_goals(student_id: str | None = None, status: str | None = None) -> list[dict]:
    """List goals, optionally filtered by student or status."""
    db = await get_db()
    try:
        query = "SELECT * FROM goals"
        params = []
        wheres = []
        if student_id:
            wheres.append("student_id = ?")
            params.append(student_id)
        if status:
            wheres.append("status = ?")
            params.append(status)
        if wheres:
            query += " WHERE " + " AND ".join(wheres)
        query += " ORDER BY created_at DESC"
        cursor = await db.execute(query, params)
        rows = await cursor.fetchall()
        results = []
        for r in rows:
            g = _row_to_dict(r)
            if g is None:
                continue
            # Quick stats
            c = await db.execute("SELECT COUNT(*) as cnt FROM jobs WHERE goal_id = ?", (g["id"],))
            row = await c.fetchone()
            g["total_jobs_found"] = row["cnt"] if row else 0
            c = await db.execute("SELECT COUNT(*) as cnt FROM applications WHERE goal_id = ?", (g["id"],))
            row = await c.fetchone()
            g["total_applications"] = row["cnt"] if row else 0
            g["total_interviews"] = 0
            g["total_offers"] = 0
            results.append(g)
        return results
    finally:
        await db.close()


async def increment_loop_count(goal_id: str) -> int:
    """Increment and return the loop count for a goal."""
    db = await get_db()
    try:
        await db.execute(
            "UPDATE goals SET loop_count = loop_count + 1, updated_at = ? WHERE id = ?",
            (_now(), goal_id),
        )
        await db.commit()
        cursor = await db.execute("SELECT loop_count FROM goals WHERE id = ?", (goal_id,))
        row = await cursor.fetchone()
        return row["loop_count"] if row else 0
    finally:
        await db.close()


# ---------------------------------------------------------------------------
# Job CRUD
# ---------------------------------------------------------------------------

async def create_job(data: dict) -> dict:
    """Create a new job record."""
    db = await get_db()
    try:
        job_id = _new_id()
        await db.execute(
            """INSERT INTO jobs (id, goal_id, title, company, description, url,
               source, location, salary_range, tech_stack, job_type, remote_type,
               match_score, gap_analysis, status, discovered_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                job_id,
                data["goal_id"],
                data["title"],
                data["company"],
                data.get("description"),
                data["url"],
                data.get("source"),
                data.get("location"),
                data.get("salary_range"),
                json.dumps(data.get("tech_stack", [])),
                data.get("job_type"),
                data.get("remote_type"),
                data.get("match_score"),
                data.get("gap_analysis"),
                data.get("status", "discovered"),
                _now(),
            ),
        )
        await db.commit()
        result = await get_job(job_id)
        return result if result is not None else {}
    finally:
        await db.close()


async def create_jobs_bulk(jobs: list[dict]) -> int:
    """Insert multiple jobs at once. Returns count inserted."""
    if not jobs:
        return 0
    db = await get_db()
    try:
        count = 0
        for data in jobs:
            job_id = _new_id()
            try:
                await db.execute(
                    """INSERT INTO jobs (id, goal_id, title, company, description, url,
                       source, location, salary_range, tech_stack, job_type, remote_type,
                       match_score, gap_analysis, status, discovered_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        job_id,
                        data["goal_id"],
                        data["title"],
                        data["company"],
                        data.get("description"),
                        data["url"],
                        data.get("source"),
                        data.get("location"),
                        data.get("salary_range"),
                        json.dumps(data.get("tech_stack", [])),
                        data.get("job_type"),
                        data.get("remote_type"),
                        data.get("match_score"),
                        data.get("gap_analysis"),
                        data.get("status", "discovered"),
                        _now(),
                    ),
                )
                count += 1
            except sqlite3.IntegrityError:
                continue
        await db.commit()
        return count
    finally:
        await db.close()


async def get_job(job_id: str) -> dict | None:
    """Get a job by ID."""
    db = await get_db()
    try:
        cursor = await db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        row = await cursor.fetchone()
        return _row_to_dict(row)
    finally:
        await db.close()


async def list_jobs(goal_id: str, status: str | None = None, limit: int = 100) -> list[dict]:
    """List jobs for a goal."""
    db = await get_db()
    try:
        query = "SELECT * FROM jobs WHERE goal_id = ?"
        params: list[Any] = [goal_id]
        if status:
            query += " AND status = ?"
            params.append(status)
        query += " ORDER BY match_score DESC NULLS LAST, discovered_at DESC LIMIT ?"
        params.append(limit)
        cursor = await db.execute(query, params)
        rows = await cursor.fetchall()
        return [d for r in rows if (d := _row_to_dict(r)) is not None]
    finally:
        await db.close()


async def update_job(job_id: str, data: dict) -> dict | None:
    """Update job fields."""
    db = await get_db()
    try:
        sets = []
        vals = []
        for key, val in data.items():
            if val is not None and key not in ("id", "goal_id", "discovered_at"):
                if key == "tech_stack":
                    val = json.dumps(val)
                sets.append(f"{key} = ?")
                vals.append(val)
        if not sets:
            return await get_job(job_id)
        vals.append(job_id)
        await db.execute(f"UPDATE jobs SET {', '.join(sets)} WHERE id = ?", vals)
        await db.commit()
        return await get_job(job_id)
    finally:
        await db.close()


# ---------------------------------------------------------------------------
# Application CRUD
# ---------------------------------------------------------------------------

async def create_application(data: dict) -> dict:
    """Create a new application."""
    db = await get_db()
    try:
        app_id = _new_id()
        now = _now()
        await db.execute(
            """INSERT INTO applications (id, job_id, goal_id, student_id,
               tailored_resume, cover_letter, status, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                app_id,
                data["job_id"],
                data["goal_id"],
                data["student_id"],
                data.get("tailored_resume"),
                data.get("cover_letter"),
                "pending",
                now,
                now,
            ),
        )
        await db.commit()
        result = await get_application(app_id)
        return result if result is not None else {}
    finally:
        await db.close()


async def get_application(app_id: str) -> dict | None:
    """Get an application by ID with joined job info."""
    db = await get_db()
    try:
        cursor = await db.execute(
            """SELECT a.*, j.title as job_title, j.company, j.match_score
               FROM applications a
               LEFT JOIN jobs j ON a.job_id = j.id
               WHERE a.id = ?""",
            (app_id,),
        )
        row = await cursor.fetchone()
        return _row_to_dict(row)
    finally:
        await db.close()


async def list_applications(
    goal_id: str | None = None,
    student_id: str | None = None,
    status: str | None = None,
    limit: int = 100,
) -> list[dict]:
    """List applications with optional filters."""
    db = await get_db()
    try:
        query = """SELECT a.*, j.title as job_title, j.company, j.match_score
                   FROM applications a
                   LEFT JOIN jobs j ON a.job_id = j.id"""
        params: list[Any] = []
        wheres = []
        if goal_id:
            wheres.append("a.goal_id = ?")
            params.append(goal_id)
        if student_id:
            wheres.append("a.student_id = ?")
            params.append(student_id)
        if status:
            wheres.append("a.status = ?")
            params.append(status)
        if wheres:
            query += " WHERE " + " AND ".join(wheres)
        query += " ORDER BY a.created_at DESC LIMIT ?"
        params.append(limit)
        cursor = await db.execute(query, params)
        rows = await cursor.fetchall()
        return [d for r in rows if (d := _row_to_dict(r)) is not None]
    finally:
        await db.close()


async def update_application(app_id: str, data: dict) -> dict | None:
    """Update application fields."""
    db = await get_db()
    try:
        sets = []
        vals = []
        for key, val in data.items():
            if val is not None and key not in ("id", "job_id", "goal_id", "student_id", "created_at"):
                sets.append(f"{key} = ?")
                vals.append(val)
        if not sets:
            return await get_application(app_id)
        sets.append("updated_at = ?")
        vals.append(_now())
        vals.append(app_id)
        await db.execute(
            f"UPDATE applications SET {', '.join(sets)} WHERE id = ?", vals
        )
        await db.commit()
        return await get_application(app_id)
    finally:
        await db.close()


# ---------------------------------------------------------------------------
# Agent Logs
# ---------------------------------------------------------------------------

async def create_agent_log(data: dict) -> dict:
    """Create an agent log entry."""
    db = await get_db()
    try:
        log_id = _new_id()
        await db.execute(
            """INSERT INTO agent_logs (id, goal_id, iteration, agent_name,
               action, thought, observation, state_before, state_after,
               duration_ms, status, error_message, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                log_id,
                data["goal_id"],
                data["iteration"],
                data["agent_name"],
                data["action"],
                data.get("thought"),
                data.get("observation"),
                json.dumps(data.get("state_before")) if data.get("state_before") else None,
                json.dumps(data.get("state_after")) if data.get("state_after") else None,
                data.get("duration_ms"),
                data.get("status", "success"),
                data.get("error_message"),
                _now(),
            ),
        )
        await db.commit()
        cursor = await db.execute("SELECT * FROM agent_logs WHERE id = ?", (log_id,))
        row = await cursor.fetchone()
        return dict(row) if row else {}
    finally:
        await db.close()


async def list_agent_logs(
    goal_id: str, limit: int = 50, agent_name: str | None = None
) -> list[dict]:
    """List agent logs for a goal."""
    db = await get_db()
    try:
        query = "SELECT * FROM agent_logs WHERE goal_id = ?"
        params: list[Any] = [goal_id]
        if agent_name:
            query += " AND agent_name = ?"
            params.append(agent_name)
        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)
        cursor = await db.execute(query, params)
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]
    finally:
        await db.close()


# ---------------------------------------------------------------------------
# Dashboard stats
# ---------------------------------------------------------------------------

async def get_dashboard_stats() -> dict:
    """Get aggregate stats for the dashboard."""
    db = await get_db()
    try:
        stats = {}

        cursor = await db.execute("SELECT COUNT(*) as cnt FROM students")
        row = await cursor.fetchone()
        stats["total_students"] = row["cnt"] if row else 0

        cursor = await db.execute("SELECT COUNT(*) as cnt FROM goals WHERE status = 'active'")
        row = await cursor.fetchone()
        stats["active_goals"] = row["cnt"] if row else 0

        cursor = await db.execute("SELECT COUNT(*) as cnt FROM jobs")
        row = await cursor.fetchone()
        stats["total_jobs_found"] = row["cnt"] if row else 0

        cursor = await db.execute("SELECT COUNT(*) as cnt FROM applications")
        row = await cursor.fetchone()
        stats["total_applications"] = row["cnt"] if row else 0

        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM applications WHERE status = 'interview_scheduled'"
        )
        row = await cursor.fetchone()
        stats["total_interviews"] = row["cnt"] if row else 0

        cursor = await db.execute(
            "SELECT COUNT(*) as cnt FROM applications WHERE status = 'offer'"
        )
        row = await cursor.fetchone()
        stats["total_offers"] = row["cnt"] if row else 0

        cursor = await db.execute(
            "SELECT AVG(match_score) as avg FROM jobs WHERE match_score IS NOT NULL"
        )
        row = await cursor.fetchone()
        stats["avg_match_score"] = round(row["avg"] or 0, 1) if row else 0.0

        # Response rate
        total_apps = stats["total_applications"]
        if total_apps > 0:
            cursor = await db.execute(
                """SELECT COUNT(*) as cnt FROM applications
                   WHERE status NOT IN ('pending', 'submitted')"""
            )
            row = await cursor.fetchone()
            responded = row["cnt"] if row else 0
            stats["response_rate"] = round((responded / total_apps) * 100, 1)
        else:
            stats["response_rate"] = 0.0

        # Recent logs
        cursor = await db.execute(
            "SELECT * FROM agent_logs ORDER BY created_at DESC LIMIT 10"
        )
        stats["recent_logs"] = [dict(r) for r in await cursor.fetchall()]
        stats["active_agents"] = []

        return stats
    finally:
        await db.close()
