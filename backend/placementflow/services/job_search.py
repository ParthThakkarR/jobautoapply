"""Job search service for PlacementFlow.

Provides job search capabilities through multiple sources:
  - Mock data (for development/testing)
  - Web scraping patterns (extensible)

Phase 2 will add:
  - JobSpy integration
  - Naukri API
  - Indeed scraping
  - LinkedIn scraping
"""

from __future__ import annotations

import logging
import random
import uuid
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Mock job data for development
# ---------------------------------------------------------------------------

_MOCK_COMPANIES = [
    {"name": "TechCorp Solutions", "type": "startup", "size": "50-200"},
    {"name": "InnovateLabs", "type": "startup", "size": "10-50"},
    {"name": "DataDriven Inc", "type": "mid-size", "size": "200-500"},
    {"name": "CloudScale Technologies", "type": "startup", "size": "50-200"},
    {"name": "AIFirst Systems", "type": "startup", "size": "10-50"},
    {"name": "WebFusion Digital", "type": "agency", "size": "50-200"},
    {"name": "MegaSoft Global", "type": "enterprise", "size": "1000+"},
    {"name": "QuantumByte Labs", "type": "startup", "size": "10-50"},
    {"name": "NexGen Platforms", "type": "mid-size", "size": "200-500"},
    {"name": "CodeCraft Studios", "type": "startup", "size": "10-50"},
    {"name": "Infosys", "type": "enterprise", "size": "1000+"},
    {"name": "Wipro Digital", "type": "enterprise", "size": "1000+"},
    {"name": "Freshworks", "type": "mid-size", "size": "500-1000"},
    {"name": "Zoho Corporation", "type": "mid-size", "size": "500-1000"},
    {"name": "Razorpay", "type": "startup", "size": "200-500"},
    {"name": "Swiggy Tech", "type": "startup", "size": "200-500"},
    {"name": "PhonePe Engineering", "type": "startup", "size": "200-500"},
    {"name": "CRED Labs", "type": "startup", "size": "50-200"},
    {"name": "Zerodha Tech", "type": "startup", "size": "50-200"},
    {"name": "Atlassian India", "type": "enterprise", "size": "1000+"},
]

_MOCK_ROLES = {
    "Full Stack Developer": {
        "tech": ["React", "Node.js", "TypeScript", "PostgreSQL", "Docker"],
        "description": "Build and maintain full-stack web applications using modern frameworks. Work with cross-functional teams to deliver scalable solutions.",
    },
    "Frontend Engineer": {
        "tech": ["React", "TypeScript", "Next.js", "TailwindCSS", "GraphQL"],
        "description": "Create stunning, performant user interfaces. Implement responsive designs and optimize for accessibility and performance.",
    },
    "Backend Engineer": {
        "tech": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "Kubernetes"],
        "description": "Design and implement robust backend services. Build APIs, manage databases, and ensure system reliability at scale.",
    },
    "ML Engineer": {
        "tech": ["Python", "PyTorch", "TensorFlow", "Scikit-learn", "AWS SageMaker"],
        "description": "Develop and deploy machine learning models. Work on NLP, computer vision, and recommendation systems.",
    },
    "DevOps Engineer": {
        "tech": ["AWS", "Docker", "Kubernetes", "Terraform", "CI/CD", "Jenkins"],
        "description": "Manage cloud infrastructure and deployment pipelines. Ensure system reliability, monitoring, and incident response.",
    },
    "Data Engineer": {
        "tech": ["Python", "Apache Spark", "Airflow", "SQL", "AWS", "Kafka"],
        "description": "Build and maintain data pipelines. Design data models and ensure data quality across the organization.",
    },
    "Mobile Developer": {
        "tech": ["React Native", "Flutter", "TypeScript", "Firebase", "GraphQL"],
        "description": "Build cross-platform mobile applications. Implement native features and optimize app performance.",
    },
    "SDE Intern": {
        "tech": ["Python", "Java", "Data Structures", "Algorithms", "SQL"],
        "description": "Software Development Engineer internship. Work on real projects, learn best practices, and contribute to production code.",
    },
}

_LOCATIONS = [
    "Bangalore, India (Remote)",
    "Mumbai, India (Hybrid)",
    "Hyderabad, India",
    "Pune, India",
    "Delhi NCR, India (Remote)",
    "Chennai, India",
    "Remote (India)",
    "Bangalore, India",
    "Gurgaon, India (Hybrid)",
    "Remote (Global)",
]

_SALARY_RANGES = [
    "₹4-8 LPA", "₹6-12 LPA", "₹8-15 LPA", "₹10-18 LPA",
    "₹12-20 LPA", "₹15-25 LPA", "₹20-35 LPA", "₹25-40 LPA",
    "₹5-10 LPA", "₹8-14 LPA",
]

_JOB_BOARDS = ["naukri", "linkedin", "indeed", "glassdoor", "wellfound", "internshala"]


def _generate_mock_jobs(
    query: str,
    location: str | None = None,
    count: int = 20,
    tech_stack: list[str] | None = None,
) -> list[dict]:
    """Generate realistic mock job listings for development."""
    jobs = []
    query_lower = query.lower()

    # Filter roles based on query
    matching_roles = []
    for role_name, role_data in _MOCK_ROLES.items():
        if (
            query_lower in role_name.lower()
            or any(q in role_name.lower() for q in query_lower.split())
            or any(t.lower() in query_lower for t in role_data["tech"])
        ):
            matching_roles.append((role_name, role_data))

    # If no match, use all roles
    if not matching_roles:
        matching_roles = list(_MOCK_ROLES.items())

    # Find exact match to use as primary (appears more often)
    primary_role = None
    for role_name, role_data in matching_roles:
        if query_lower == role_name.lower() or query_lower in role_name.lower():
            primary_role = (role_name, role_data)
            break

    for i in range(count):
        # 70% of jobs are the exact target role, 30% are related roles
        if primary_role and random.random() < 0.7:
            role_name, role_data = primary_role
        else:
            role_name, role_data = random.choice(matching_roles)
        company = random.choice(_MOCK_COMPANIES)
        loc = location or random.choice(_LOCATIONS)
        salary = random.choice(_SALARY_RANGES)
        source = random.choice(_JOB_BOARDS)

        # Determine remote type
        remote_type = "onsite"
        if "remote" in loc.lower():
            remote_type = "remote"
        elif "hybrid" in loc.lower():
            remote_type = "hybrid"

        # Generate a realistic-looking URL
        company_slug = company["name"].lower().replace(" ", "-").replace(".", "")
        role_slug = role_name.lower().replace(" ", "-")
        job_url = f"https://{source}.com/jobs/{company_slug}/{role_slug}-{random.randint(10000, 99999)}"

        description = (
            f"**{role_name} at {company['name']}**\n\n"
            f"{role_data['description']}\n\n"
            f"**Requirements:**\n"
            + "\n".join(f"- {t}" for t in role_data["tech"])
            + f"\n\n**Company:** {company['name']} ({company['type']}, {company['size']} employees)\n"
            f"**Location:** {loc}\n"
            f"**Compensation:** {salary}\n"
        )

        jobs.append({
            "title": role_name,
            "company": company["name"],
            "description": description,
            "url": job_url,
            "source": source,
            "location": loc,
            "salary_range": salary,
            "tech_stack": role_data["tech"],
            "job_type": "full-time" if "intern" not in role_name.lower() else "internship",
            "remote_type": remote_type,
        })

    return jobs


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def search_jobs(
    query: str,
    location: str | None = None,
    tech_stack: list[str] | None = None,
    count: int = 20,
    sources: list[str] | None = None,
) -> list[dict]:
    """Search for jobs matching the given criteria.

    Currently uses mock data that respects the student's target role/tech stack.
    Phase 2 will integrate real job board APIs.

    Args:
        query: Job title or keyword query.
        location: Location filter.
        tech_stack: Required technologies.
        count: Maximum results to return.
        sources: Job boards to search (e.g., ["naukri", "linkedin"]).

    Returns:
        List of job dicts with title, company, description, url, etc.
    """
    logger.info("Searching jobs: query=%s, location=%s, count=%d", query, location, count)

    # Phase 1: Mock data — now respects the query/target_role instead of random
    jobs = _generate_mock_jobs(query, location, count, tech_stack)

    # Filter by tech stack if specified
    if tech_stack:
        tech_lower = {t.lower() for t in tech_stack}
        scored = []
        for job in jobs:
            job_tech = {t.lower() for t in job.get("tech_stack", [])}
            overlap = len(tech_lower & job_tech)
            scored.append((overlap, job))
        scored.sort(key=lambda x: x[0], reverse=True)
        jobs = [j for _, j in scored]

    return jobs[:count]


async def get_job_details(url: str) -> dict | None:
    """Fetch full job details from a URL.

    Phase 2: Will actually scrape the URL.
    For now, returns None (details already in search results).
    """
    logger.info("Fetching job details: %s", url)
    return None
