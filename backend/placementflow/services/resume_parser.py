"""Resume parsing and text extraction service.

Handles:
  - PDF resume extraction (via PyPDF2)
  - DOCX resume extraction (via python-docx)
  - Plain text resume
  - Skill extraction via LLM
  - ATS score estimation
"""

from __future__ import annotations

import logging
import re
from io import BytesIO
from pathlib import Path
from typing import Optional

from placementflow.services.llm_client import llm_call, llm_json

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Text extraction
# ---------------------------------------------------------------------------

async def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from a PDF file."""
    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(BytesIO(file_bytes))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
        return "\n\n".join(pages)
    except Exception as e:
        logger.error("PDF extraction failed: %s", e)
        return ""


async def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from a DOCX file."""
    try:
        from docx import Document
        doc = Document(BytesIO(file_bytes))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs)
    except Exception as e:
        logger.error("DOCX extraction failed: %s", e)
        return ""


async def extract_text(file_bytes: bytes, filename: str) -> str:
    """Extract text from a resume file based on extension."""
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        return await extract_text_from_pdf(file_bytes)
    elif ext in (".docx", ".doc"):
        return await extract_text_from_docx(file_bytes)
    elif ext in (".txt", ".md"):
        return file_bytes.decode("utf-8", errors="replace")
    else:
        logger.warning("Unsupported file type: %s", ext)
        return file_bytes.decode("utf-8", errors="replace")


# ---------------------------------------------------------------------------
# LLM-powered analysis
# ---------------------------------------------------------------------------

async def analyze_resume(resume_text: str) -> dict:
    """Analyze a resume using LLM to extract structured information.

    Returns:
        Dict with keys: skills, experience_years, education, strengths,
        weaknesses, suggestions, ats_score, summary
    """
    if not resume_text.strip():
        return {
            "skills_extracted": [],
            "experience_years": 0,
            "education": {},
            "strengths": [],
            "weaknesses": [],
            "suggestions": [],
            "ats_score": 0.0,
            "summary": "No resume text provided.",
        }

    prompt = f"""Analyze this resume and extract structured information.

RESUME:
{resume_text[:8000]}

Return a JSON object with these fields:
{{
    "full_name": "Candidate's full name",
    "email": "email@example.com",
    "phone": "phone number if found",
    "linkedin_url": "full LinkedIn URL if found",
    "github_url": "full GitHub URL if found",
    "location": "City, State, Country if found",
    "skills_extracted": ["skill1", "skill2", ...],
    "experience_years": <integer>,
    "education": {{
        "degree": "...",
        "field": "...",
        "institution": "...",
        "year": "..."
    }},
    "strengths": ["strength1", "strength2", ...],
    "weaknesses": ["weakness1", "weakness2", ...],
    "suggestions": [
        "Specific actionable suggestion 1",
        "Specific actionable suggestion 2",
        ...
    ],
    "ats_score": <float 0-100>,
    "summary": "Brief 2-3 sentence professional summary"
}}

Guidelines:
- Extract the candidate's full name, email, phone, LinkedIn URL, GitHub URL, and location
- Extract ALL technical and soft skills mentioned
- Estimate years of experience from work history dates
- Identify concrete strengths from achievements/metrics
- Flag weaknesses like missing metrics, poor formatting, gaps
- Give specific, actionable suggestions to improve the resume
- ATS score: rate how well this resume would pass ATS systems (0-100)
"""

    try:
        result = await llm_json(prompt, temperature=0.3)
        if isinstance(result, dict):
            # Ensure all expected fields exist
            return {
                "full_name": result.get("full_name", ""),
                "email": result.get("email", ""),
                "phone": result.get("phone", ""),
                "linkedin_url": result.get("linkedin_url", ""),
                "github_url": result.get("github_url", ""),
                "location": result.get("location", ""),
                "skills_extracted": result.get("skills_extracted", []),
                "experience_years": result.get("experience_years", 0),
                "education": result.get("education", {}),
                "strengths": result.get("strengths", []),
                "weaknesses": result.get("weaknesses", []),
                "suggestions": result.get("suggestions", []),
                "ats_score": float(result.get("ats_score", 0)),
                "summary": result.get("summary", ""),
            }
    except Exception as e:
        logger.error("Resume analysis failed: %s", e)

    return {
        "skills_extracted": _extract_skills_basic(resume_text),
        "experience_years": _estimate_years_basic(resume_text),
        "education": {},
        "strengths": [],
        "weaknesses": ["Could not analyze resume with AI"],
        "suggestions": ["Ensure resume is well-formatted and readable"],
        "ats_score": 50.0,
        "summary": "Resume analysis incomplete.",
    }


# ---------------------------------------------------------------------------
# Basic fallback extractors (no LLM needed)
# ---------------------------------------------------------------------------

# Common tech skills for pattern matching
_SKILL_PATTERNS = [
    "python", "javascript", "typescript", "java", "c\\+\\+", "c#", "go", "rust",
    "react", "angular", "vue", "next\\.?js", "node\\.?js", "express",
    "django", "flask", "fastapi", "spring", "spring boot",
    "html", "css", "tailwind", "bootstrap", "sass",
    "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform",
    "git", "github", "gitlab", "ci/cd", "jenkins",
    "rest", "graphql", "grpc", "websocket",
    "machine learning", "deep learning", "nlp", "computer vision",
    "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy",
    "linux", "unix", "bash", "powershell",
    "agile", "scrum", "jira", "confluence",
    "figma", "photoshop", "illustrator",
]


def _extract_skills_basic(text: str) -> list[str]:
    """Extract skills using regex patterns (fallback when LLM unavailable)."""
    text_lower = text.lower()
    found = []
    for pattern in _SKILL_PATTERNS:
        if re.search(r"\b" + pattern + r"\b", text_lower):
            # Normalize the skill name
            skill = pattern.replace("\\+", "+").replace("\\.", ".").replace("\\?", "")
            found.append(skill.title() if len(skill) > 3 else skill.upper())
    return sorted(set(found))


def _estimate_years_basic(text: str) -> int:
    """Estimate years of experience from date patterns in text."""
    # Look for patterns like "2019 - 2023" or "2019 - Present"
    import re
    from datetime import datetime
    current_year = datetime.now().year

    year_ranges = re.findall(
        r"(20\d{2})\s*[-–—to]+\s*(20\d{2}|present|current|now)",
        text.lower()
    )

    total_years = 0
    for start, end in year_ranges:
        start_year = int(start)
        if end in ("present", "current", "now"):
            end_year = current_year
        else:
            end_year = int(end)
        total_years += max(0, end_year - start_year)

    return min(total_years, 50)  # Cap at 50 to avoid absurd values
