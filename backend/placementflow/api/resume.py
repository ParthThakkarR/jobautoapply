"""Resume API — Upload, parse, and optimize resumes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, UploadFile, File, Form

from placementflow import database as db
from placementflow.models import StudentCreate, StudentResponse, ResumeAnalysis
from placementflow.services.resume_parser import extract_text, analyze_resume
from placementflow.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/resume", tags=["resume"])


@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    student_id: str | None = Form(None),
    full_name: str = Form(""),
    email: str = Form(""),
):
    """Upload and parse a resume file.

    If student_id is provided, updates existing student.
    Otherwise creates a new student with the provided name and email.
    """
    # Read file
    file_bytes = await file.read()
    filename = file.filename or "resume.pdf"

    # Extract text
    resume_text = await extract_text(file_bytes, filename)
    if not resume_text.strip():
        raise HTTPException(
            status_code=400,
            detail="Could not extract text from the uploaded file. Please upload a PDF, DOCX, or TXT file."
        )

    # Save file
    settings = get_settings()
    save_path = settings.RESUME_DIR / filename
    save_path.write_bytes(file_bytes)

    # Analyze resume
    analysis = await analyze_resume(resume_text)

    # Create or update student
    if student_id:
        student = await db.get_student(student_id)
        if not student:
            raise HTTPException(status_code=404, detail="Student not found")
        student = await db.update_student(student_id, {
            "resume_text": resume_text,
            "resume_path": str(save_path),
            "skills": analysis.get("skills_extracted", []),
            "experience_years": analysis.get("experience_years", 0),
            "education": analysis.get("education", {}),
            "phone": analysis.get("phone") or student.get("phone"),
            "linkedin_url": analysis.get("linkedin_url") or student.get("linkedin_url"),
            "github_url": analysis.get("github_url") or student.get("github_url"),
        })
    else:
        if not full_name or not email:
            raise HTTPException(
                status_code=400,
                detail="full_name and email are required for new students"
            )
        # Check if student exists by email
        existing = await db.get_student_by_email(email)
        if existing:
            student = await db.update_student(existing["id"], {
                "resume_text": resume_text,
                "resume_path": str(save_path),
                "skills": analysis.get("skills_extracted", []),
                "experience_years": analysis.get("experience_years", 0),
                "education": analysis.get("education", {}),
                "phone": analysis.get("phone") or existing.get("phone"),
                "linkedin_url": analysis.get("linkedin_url") or existing.get("linkedin_url"),
                "github_url": analysis.get("github_url") or existing.get("github_url"),
            })
        else:
            student = await db.create_student({
                "full_name": full_name or analysis.get("full_name", "Candidate"),
                "email": email or analysis.get("email", ""),
                "phone": analysis.get("phone"),
                "linkedin_url": analysis.get("linkedin_url"),
                "github_url": analysis.get("github_url"),
                "resume_text": resume_text,
                "resume_path": str(save_path),
                "skills": analysis.get("skills_extracted", []),
                "experience_years": analysis.get("experience_years", 0),
                "education": analysis.get("education", {}),
            })

    return {
        "student": StudentResponse(**student) if student else None,
        "analysis": ResumeAnalysis(**analysis),
        "message": "Resume uploaded and analyzed successfully",
    }


@router.post("/analyze")
async def analyze_resume_text(resume_text: str = Form(...)):
    """Analyze resume text without uploading a file."""
    if not resume_text.strip():
        raise HTTPException(status_code=400, detail="Resume text is empty")

    analysis = await analyze_resume(resume_text)
    return ResumeAnalysis(**analysis)


@router.get("/students", response_model=list[StudentResponse])
async def list_students():
    """List all registered students."""
    students = await db.list_students()
    return [StudentResponse(**s) for s in students]


@router.get("/students/{student_id}", response_model=StudentResponse)
async def get_student(student_id: str):
    """Get a specific student by ID."""
    student = await db.get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return StudentResponse(**student)


@router.post("/students", response_model=StudentResponse)
async def create_student(data: StudentCreate):
    """Create a new student (without resume)."""
    existing = await db.get_student_by_email(data.email)
    if existing:
        raise HTTPException(status_code=409, detail="Student with this email already exists")

    student = await db.create_student(data.model_dump())
    if not student:
        raise HTTPException(status_code=500, detail="Failed to create student")
    return StudentResponse(**student)
