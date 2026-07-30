"""Applications API — Track and manage job applications."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from placementflow import database as db
from placementflow.models import ApplicationCreate, ApplicationResponse, ApplicationUpdate

router = APIRouter(prefix="/api/applications", tags=["applications"])


@router.get("", response_model=list[ApplicationResponse])
async def list_applications(
    goal_id: str | None = None,
    student_id: str | None = None,
    status: str | None = None,
    limit: int = 100,
):
    """List applications with optional filters."""
    apps = await db.list_applications(
        goal_id=goal_id, student_id=student_id, status=status, limit=limit
    )
    return [ApplicationResponse(**a) for a in apps]


@router.get("/{app_id}", response_model=ApplicationResponse)
async def get_application(app_id: str):
    """Get a specific application by ID."""
    app = await db.get_application(app_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    return ApplicationResponse(**app)


from fastapi.responses import HTMLResponse, FileResponse
import tempfile, os, asyncio

@router.get("/{app_id}/resume/html", response_class=HTMLResponse)
async def get_application_resume_html(app_id: str):
    """Get the raw HTML tailored resume for a specific application."""
    app = await db.get_application(app_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    
    html = app.get("tailored_resume")
    if not html:
        return HTMLResponse("<html><body><h2>No tailored resume available yet.</h2></body></html>", status_code=404)
        
    return HTMLResponse(content=html)


@router.get("/{app_id}/resume/pdf")
async def get_application_resume_pdf(app_id: str):
    """Get the tailored resume as an A4 PDF."""
    app = await db.get_application(app_id)
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    html = app.get("tailored_resume")
    if not html:
        raise HTTPException(status_code=404, detail="No tailored resume available yet")

    # Generate PDF in background thread (Playwright is sync)
    def _gen_pdf() -> str:
        from playwright.sync_api import sync_playwright
        tmp = os.path.join(tempfile.gettempdir(), f"resume_{app_id}.pdf")
        # Fix padding for A4 fit (resumes stored with old 45px padding)
        pdf_html = html.replace("padding: 25px 45px 15px 45px;", "padding: 28px 35px 18px 35px;")
        pdf_html = pdf_html.replace("padding: 0px 45px 18px 45px;", "padding: 0px 35px 18px 35px;")
        pdf_html = pdf_html.replace('font-size: 28pt;', 'font-size: 26pt;')
        pdf_html = pdf_html.replace('font-size: 11.5pt;', 'font-size: 12pt;')
        pdf_html = pdf_html.replace('font-size: 9.5pt;', 'font-size: 10pt;')
        pdf_html = pdf_html.replace('font-size: 8.5pt;', 'font-size: 9pt;')
        pdf_html = pdf_html.replace('line-height: 1.35;', 'line-height: 1.5;')
        pdf_html = pdf_html.replace('margin-bottom: 12px;', 'margin-bottom: 16px;')
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 794, "height": 1123})
            page.set_content(pdf_html, wait_until="networkidle")
            page.pdf(path=tmp, format="A4", print_background=True, margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
            browser.close()
        return tmp

    tmp_path = await asyncio.to_thread(_gen_pdf)
    filename = f"resume_{app.get('job_title', 'tailored')}.pdf".replace(" ", "_")
    return FileResponse(tmp_path, media_type="application/pdf", filename=filename, headers={"Cache-Control": "no-cache"})


@router.patch("/{app_id}", response_model=ApplicationResponse)
async def update_application(app_id: str, data: ApplicationUpdate):
    """Update application status or details."""
    existing = await db.get_application(app_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Application not found")

    update_data = data.model_dump(exclude_none=True)
    app = await db.update_application(app_id, update_data)
    if not app:
        raise HTTPException(status_code=500, detail="Failed to update application")
    return ApplicationResponse(**app)


@router.get("/goal/{goal_id}/jobs", response_model=list)
async def list_jobs_for_goal(goal_id: str, status: str | None = None, limit: int = 100):
    """List all discovered/matched jobs for a goal."""
    from placementflow.models import JobResponse
    jobs = await db.list_jobs(goal_id, status=status, limit=limit)
    return [JobResponse(**j) for j in jobs]
