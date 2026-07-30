"""Resume HTML template renderer.

Takes structured tailored data and renders it into a professional
single-page A4 HTML resume matching the user's custom design.
"""

from __future__ import annotations

_CSS = r"""
    @page {
        size: A4;
        margin: 0;
        background-color: #ffffff;
    }
    body {
        font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
        font-size: 9.5pt;
        color: #334155;
        line-height: 1.35;
        margin: 0;
        padding: 0;
        border-top: 8px solid #0f172a;
    }
    *, *::before, *::after { box-sizing: border-box; }

    .header-bar {
        background-color: #ffffff;
        padding: 20px 30px 12px 30px;
        border-bottom: 2px solid #e2e8f0;
        margin-bottom: 12px;
    }
    .header-table {
        width: 100%;
        border-collapse: collapse;
    }
    .header-table td {
        vertical-align: middle;
    }
    .name {
        font-size: 28pt;
        font-weight: 800;
        margin: 0;
        color: #0f172a;
        letter-spacing: 2px;
        line-height: 1.1;
        text-transform: uppercase;
    }
    .job-title {
        font-size: 11.5pt;
        font-weight: 600;
        color: #0284c7;
        letter-spacing: 1.5px;
        margin-top: 4px;
        text-transform: uppercase;
    }
    .contact-info {
        text-align: right;
        font-size: 8.5pt;
        color: #334155;
        line-height: 1.5;
    }
    .contact-info a {
        color: #334155;
        text-decoration: none;
    }
    .contact-line {
        margin-bottom: 2px;
        white-space: nowrap;
    }
    .contact-icon {
        width: 11px;
        height: 11px;
        fill: #0284c7;
        vertical-align: -1px;
        margin-right: 5px;
    }
    .main-content {
        padding: 0px 30px 14px 30px;
    }
    .summary {
        font-size: 9pt;
        color: #1e293b;
        background-color: #f8fafc;
        border-left: 4px solid #0284c7;
        padding: 8px 12px;
        margin-bottom: 12px;
        text-align: justify;
    }
    .section-title {
        font-size: 11.5pt;
        color: #0f172a;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-top: 0;
        margin-bottom: 8px;
        display: flex;
        align-items: center;
        page-break-after: avoid;
    }
    .section-title::after {
        content: "";
        flex-grow: 1;
        height: 2px;
        background-color: #e2e8f0;
        margin-left: 12px;
    }
    .skills-table {
        width: 100%;
        margin-bottom: 12px;
        border-collapse: collapse;
    }
    .skills-table td {
        padding: 2px 0;
        vertical-align: top;
    }
    .skill-name {
        font-weight: 700;
        color: #0f172a;
        width: 22%;
        font-size: 8.5pt;
    }
    .skill-dots {
        width: 2%;
        color: #94a3b8;
        font-weight: bold;
    }
    .skill-details {
        width: 76%;
        color: #475569;
        font-size: 8.5pt;
    }
    .edu-table {
        width: 100%;
        margin-bottom: 6px;
        border-collapse: collapse;
    }
    .edu-table td {
        vertical-align: top;
        padding-bottom: 2px;
    }
    .edu-title {
        font-weight: 700;
        color: #0f172a;
        font-size: 9.5pt;
    }
    .edu-inst {
        color: #0284c7;
        font-weight: 600;
        font-size: 8.5pt;
    }
    .edu-date {
        text-align: right;
        font-size: 8.5pt;
        font-weight: 600;
        color: #64748b;
    }
    .item-header {
        width: 100%;
        margin-bottom: 2px;
        border-collapse: collapse;
    }
    .item-header td {
        vertical-align: bottom;
    }
    .item-title {
        font-size: 10pt;
        font-weight: 700;
        color: #0f172a;
    }
    .item-role {
        font-size: 9pt;
        color: #0284c7;
        font-weight: 600;
    }
    .tech-stack {
        font-size: 8pt;
        font-family: monospace;
        color: #0f172a;
        background-color: #f1f5f9;
        padding: 2px 5px;
        border-radius: 4px;
        display: inline-block;
        margin-bottom: 4px;
        border: 1px solid #cbd5e1;
    }
    ul {
        margin-top: 0;
        margin-bottom: 10px;
        padding-left: 18px;
    }
    li {
        margin-bottom: 3px;
        text-align: justify;
        font-size: 8.5pt;
        color: #334155;
    }
"""

# SVG icons for contact info
_ICON_LOCATION = '<svg class="contact-icon" viewBox="0 0 24 24"><path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/></svg>'
_ICON_PHONE = '<svg class="contact-icon" viewBox="0 0 24 24"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z"/></svg>'
_ICON_EMAIL = '<svg class="contact-icon" viewBox="0 0 24 24"><path d="M20 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4l-8 5-8-5V6l8 5 8-5v2z"/></svg>'
_ICON_GITHUB = '<svg class="contact-icon" viewBox="0 0 24 24"><path d="M12 0c-6.626 0-12 5.373-12 12 0 5.302 3.438 9.8 8.207 11.387.599.111.793-.261.793-.577v-2.234c-3.338.726-4.033-1.416-4.033-1.416-.546-1.387-1.333-1.756-1.333-1.756-1.089-.745.083-.729.083-.729 1.205.084 1.839 1.237 1.839 1.237 1.07 1.834 2.807 1.304 3.492.997.107-.775.418-1.305.762-1.604-2.665-.305-5.467-1.334-5.467-5.931 0-1.311.469-2.381 1.236-3.221-.124-.303-.535-1.524.117-3.176 0 0 1.008-.322 3.301 1.23.957-.266 1.983-.399 3.003-.404 1.02.005 2.047.138 3.006.404 2.291-1.552 3.297-1.23 3.297-1.23.653 1.653.242 2.874.118 3.176.77.84 1.235 1.911 1.235 3.221 0 4.609-2.807 5.624-5.479 5.921.43.372.823 1.102.823 2.222v3.293c0 .319.192.694.801.576 4.765-1.589 8.199-6.086 8.199-11.386 0-6.627-5.373-12-12-12z"/></svg>'
_ICON_LINKEDIN = '<svg class="contact-icon" viewBox="0 0 24 24"><path d="M19 0h-14c-2.761 0-5 2.239-5 5v14c0 2.761 2.239 5 5 5h14c2.762 0 5-2.239 5-5v-14c0-2.761-2.238-5-5-5zm-11 19h-3v-11h3v11zm-1.5-12.268c-.966 0-1.75-.79-1.75-1.764s.784-1.764 1.75-1.764 1.75.79 1.75 1.764-.783 1.764-1.75 1.764zm13.5 12.268h-3v-5.604c0-3.368-4-3.113-4 0v5.604h-3v-11h3v1.765c1.396-2.586 7-2.777 7 2.476v6.759z"/></svg>'


def _escape(text: str) -> str:
    """HTML-escape text."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _render_contact(student: dict) -> str:
    """Render the contact info column from student data."""
    lines = []

    location = student.get("location", "Rajkot, Gujarat, India")
    lines.append(f'<div class="contact-line">{_ICON_LOCATION}{_escape(location)}</div>')

    phone = student.get("phone", "")
    if phone:
        lines.append(
            f'<div class="contact-line">{_ICON_PHONE}'
            f'<a href="tel:{_escape(phone)}">{_escape(phone)}</a></div>'
        )

    email = student.get("email", "")
    if email:
        lines.append(
            f'<div class="contact-line">{_ICON_EMAIL}'
            f'<a href="mailto:{_escape(email)}">{_escape(email)}</a></div>'
        )

    github = student.get("github_url", "")
    if github:
        display = github.replace("https://", "").replace("http://", "")
        lines.append(
            f'<div class="contact-line">{_ICON_GITHUB}'
            f'<a href="{_escape(github)}">{_escape(display)}</a></div>'
        )

    linkedin = student.get("linkedin_url", "")
    if linkedin:
        display = linkedin.replace("https://www.", "").replace("https://", "").replace("http://", "")
        lines.append(
            f'<div class="contact-line">{_ICON_LINKEDIN}'
            f'<a href="{_escape(linkedin)}">{_escape(display)}</a></div>'
        )

    return "\n                ".join(lines)


def _render_education(education_list: list[dict]) -> str:
    """Render education entries."""
    html = ""
    for edu in education_list:
        date_line = _escape(edu.get("dates", ""))
        gpa_line = _escape(edu.get("gpa", ""))
        right_col = date_line
        if gpa_line:
            right_col += f"<br>\n                {gpa_line}"
        html += f"""
    <table class="edu-table">
        <tr>
            <td>
                <div class="edu-title">{_escape(edu.get('degree', ''))}</div>
                <div class="edu-inst">{_escape(edu.get('institution', ''))}</div>
            </td>
            <td class="edu-date">
                {right_col}
            </td>
        </tr>
    </table>
"""
    return html


def _render_skills(skills_categories: list[dict]) -> str:
    """Render skills table rows."""
    rows = ""
    for cat in skills_categories:
        rows += f"""        <tr>
            <td class="skill-name">{_escape(cat.get('category', ''))}</td>
            <td class="skill-dots">:</td>
            <td class="skill-details">{_escape(cat.get('skills', ''))}</td>
        </tr>
"""
    return f'    <table class="skills-table">\n{rows}    </table>'


def _render_projects(projects: list[dict]) -> str:
    """Render project entries."""
    html = ""
    for proj in projects:
        title = _escape(proj.get("title", ""))
        role = _escape(proj.get("role", ""))
        tech = _escape(proj.get("tech_stack", ""))
        bullets_html = ""
        for bullet in proj.get("bullets", []):
            bullets_html += f"        <li>{_escape(bullet)}</li>\n"

        html += f"""
    <table class="item-header">
        <tr>
            <td class="item-title">{title} <span style="font-weight:normal; color:#94a3b8;">|</span> <span class="item-role">{role}</span></td>
        </tr>
    </table>
    <div class="tech-stack">Tech: {tech}</div>
    <ul>
{bullets_html}    </ul>
"""
    return html


def _render_additional(additional: list[dict]) -> str:
    """Render additional info section."""
    if not additional:
        return ""
    rows = ""
    for item in additional:
        rows += f"""        <tr>
            <td class="skill-name">{_escape(item.get('label', ''))}</td>
            <td class="skill-dots">:</td>
            <td class="skill-details">{_escape(item.get('value', ''))}</td>
        </tr>
"""
    return f"""
    <h2 class="section-title">Additional Information</h2>
    <table class="skills-table" style="margin-bottom: 0;">
{rows}    </table>"""


def render_resume_html(student: dict, tailored_data: dict) -> str:
    """Render a complete single-page A4 HTML resume.

    Args:
        student: Student record dict (name, email, phone, github, linkedin, etc.)
        tailored_data: Structured dict from the LLM with tailored content:
            {
                "target_title": "Full Stack Developer",
                "profile_summary": "...",
                "education": [
                    {"degree": "...", "institution": "...", "dates": "...", "gpa": "..."}
                ],
                "skills": [
                    {"category": "Frontend", "skills": "React, Next.js, ..."}
                ],
                "projects": [
                    {
                        "title": "ProjectName",
                        "role": "Role Description",
                        "tech_stack": "React, Node.js, ...",
                        "bullets": ["Bullet 1", "Bullet 2", "Bullet 3"]
                    }
                ],
                "additional": [
                    {"label": "Languages", "value": "English, Hindi"}
                ]
            }

    Returns:
        Complete HTML string for a single-page A4 resume.
    """
    full_name = student.get("full_name", "Candidate")
    target_title = tailored_data.get("target_title", "Software Developer")
    profile_summary = tailored_data.get("profile_summary", "")
    education = tailored_data.get("education", [])
    skills = tailored_data.get("skills", [])
    projects = tailored_data.get("projects", [])
    additional = tailored_data.get("additional", [])

    contact_html = _render_contact(student)
    education_html = _render_education(education)
    skills_html = _render_skills(skills)
    projects_html = _render_projects(projects)
    additional_html = _render_additional(additional)

    # Section title for projects — use generic "Projects" or tailor to the role
    projects_section_title = tailored_data.get("projects_section_title", "Projects")

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
{_CSS}
</style>
</head>
<body>

<div class="header-bar">
    <table class="header-table">
        <tr>
            <td style="width: 55%;">
                <h1 class="name">{_escape(full_name)}</h1>
                <div class="job-title">{_escape(target_title)}</div>
            </td>
            <td class="contact-info">
                {contact_html}
            </td>
        </tr>
    </table>
</div>

<div class="main-content">

    <div class="summary">
        <strong>PROFILE:</strong> {_escape(profile_summary)}
    </div>

    <h2 class="section-title">Education</h2>
{education_html}
    <h2 class="section-title">Technical Skills</h2>
{skills_html}
    <h2 class="section-title">{_escape(projects_section_title)}</h2>
{projects_html}
{additional_html}
</div>

</body>
</html>"""
