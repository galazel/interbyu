"""Provider payload -> our shape.

Ported from the frontend's job-service.js (mapDatePosted, mapEmploymentType,
extractSalary) and extended with skill extraction, because JSearch returns prose
descriptions and both our facets and the screening agent want structured skills.
"""

import re
from datetime import datetime, timezone
from typing import Any, Optional

DATE_POSTED = {
    "24h": "today",
    "today": "today",
    "week": "week",
    "month": "month",
    "all": "all",
}

EMPLOYMENT_TYPE = {
    "fulltime": "FULLTIME",
    "parttime": "PARTTIME",
    "contract": "CONTRACTOR",
    "internship": "INTERN",
}

EXPERIENCE_HINTS = {
    "internship": ("intern", "internship", "ojt", "trainee"),
    "entry": ("entry level", "entry-level", "junior", "graduate", "fresh grad"),
    "associate": ("associate",),
    "mid": ("mid level", "mid-level", "intermediate", "3+ years", "4+ years"),
    "senior": ("senior", "sr.", "lead", "principal", "staff", "5+ years", "manager"),
}

# Curated taxonomy first; an LLM pass is only worth paying for when this is thin.
SKILL_TAXONOMY = [
    "Python", "Java", "JavaScript", "TypeScript", "Go", "Rust", "C#", "C++", "PHP",
    "Ruby", "Kotlin", "Swift", "Scala", "R", "SQL", "NoSQL",
    "React", "Angular", "Vue", "Next.js", "Node.js", "Django", "Flask", "FastAPI",
    "Spring Boot", "Spring", ".NET", "Laravel", "Rails", "Express",
    "PostgreSQL", "MySQL", "MongoDB", "Redis", "Elasticsearch", "Cassandra",
    "AWS", "Azure", "GCP", "Docker", "Kubernetes", "Terraform", "Ansible",
    "Jenkins", "GitHub Actions", "CI/CD", "Linux", "Kafka", "RabbitMQ", "gRPC",
    "GraphQL", "REST", "Microservices", "Distributed Systems", "System Design",
    "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", "scikit-learn",
    "Pandas", "NumPy", "Spark", "Airflow", "Tableau", "Power BI", "Excel",
    "Git", "Agile", "Scrum", "TDD", "MLOps", "Statistics",
    "HTML", "CSS", "Tailwind", "Figma", "Selenium", "Cypress", "Jest",
]

_SALARY_RE = re.compile(
    r"(?:SALARY|COMPENSATION|PAY)[^\n]{0,20}?\$?\s*([\d,]+)\s*(?:-|to|–)\s*\$?\s*([\d,]+)",
    re.IGNORECASE,
)

_BULLET_RE = re.compile(r"^[\s]*[-•*·]\s*(.+)$", re.MULTILINE)


def map_date_posted(value: Optional[str]) -> str:
    return DATE_POSTED.get((value or "").lower(), "all")


def map_employment_type(value: Optional[str]) -> Optional[str]:
    return EMPLOYMENT_TYPE.get((value or "").lower())


def extract_salary_text(job: dict[str, Any]) -> Optional[str]:
    """Prefer the provider's own string; fall back to mining the description."""
    if job.get("job_salary_string"):
        return job["job_salary_string"]

    minimum, maximum = job.get("job_min_salary"), job.get("job_max_salary")
    if minimum and maximum:
        currency = job.get("job_salary_currency") or "$"
        period = (job.get("job_salary_period") or "year").lower()
        return f"{currency}{int(minimum):,} - {currency}{int(maximum):,} / {period}"

    description = job.get("job_description") or ""
    match = _SALARY_RE.search(description)
    if match:
        return f"${match.group(1)} - ${match.group(2)} / year"

    return None


def extract_skills(*texts: Optional[str]) -> list[str]:
    """Word-boundary match against the taxonomy, preserving canonical casing."""
    blob = " ".join(text for text in texts if text)
    if not blob:
        return []

    found = []
    for skill in SKILL_TAXONOMY:
        pattern = r"(?<![A-Za-z0-9])" + re.escape(skill) + r"(?![A-Za-z0-9])"
        if re.search(pattern, blob, re.IGNORECASE):
            found.append(skill)

    return found


def infer_experience_level(*texts: Optional[str]) -> Optional[str]:
    """Seniority from the title first, then the body.

    Callers pass title before description. Searching them as one blob lets a
    passing mention outrank the title — an internship whose description says
    "pair with a senior engineer weekly" reads as senior, which is exactly
    backwards. The title is the authoritative claim, so it is asked alone and
    the description is only consulted when the title says nothing.
    """
    ordered = ("senior", "mid", "associate", "entry", "internship")

    for text in texts:
        blob = (text or "").lower()
        if not blob:
            continue
        for level in ordered:
            if any(hint in blob for hint in EXPERIENCE_HINTS[level]):
                return level

    return None


def extract_requirements(description: Optional[str]) -> list[str]:
    if not description:
        return []
    bullets = [b.strip() for b in _BULLET_RE.findall(description)]
    return [b for b in bullets if 10 <= len(b) <= 300][:25]


def _parse_datetime(value: Any) -> Optional[datetime]:
    if not value:
        return None
    if isinstance(value, (int, float)):
        try:
            return datetime.fromtimestamp(value, tz=timezone.utc)
        except (OSError, ValueError, OverflowError):
            return None
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def to_job_detail(job: Any) -> "JobDetail":
    """Adapt a stored ExternalJob to the JobDetail the AI agents expect.

    The agents were written against the provider's vocabulary; the database
    uses ours. This is the one place that translation happens, so screening and
    the interview cannot drift into describing the same posting differently.
    """
    from app.schemas.job_details import JobDetail

    return JobDetail(
        job_id=job.external_job_id or job.id,
        job_title=job.title,
        employer_name=job.company,
        job_description=job.description or "",
        employment_type=job.employment_type,
        job_city=job.city,
        job_country=job.country,
        experience_required=job.experience_level,
        required_skills=list(job.skills or []),
        preferred_skills=[],
        responsibilities=list(job.requirements or []),
        qualifications=list(job.requirements or []),
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        salary_currency=job.salary_currency,
        remote=job.is_remote,
        apply_link=job.source_url,
    )


def normalize_job(raw: dict[str, Any], provider: str = "jsearch") -> dict[str, Any]:
    """Map one provider record onto ExternalJob column values."""
    description = raw.get("job_description") or ""
    title = raw.get("job_title") or "Untitled role"

    location = raw.get("job_location") or ", ".join(
        part for part in (raw.get("job_city"), raw.get("job_state"), raw.get("job_country"))
        if part
    ) or None

    return {
        "provider": provider,
        "external_job_id": str(raw.get("job_id") or raw.get("id") or ""),
        "title": title,
        "company": raw.get("employer_name") or "Unknown company",
        "company_logo_url": raw.get("employer_logo"),
        "description": description,
        "location": location,
        "city": raw.get("job_city"),
        "country": raw.get("job_country"),
        "is_remote": bool(raw.get("job_is_remote", False)),
        "employment_type": raw.get("job_employment_type"),
        "experience_level": infer_experience_level(title, description),
        "salary_min": raw.get("job_min_salary"),
        "salary_max": raw.get("job_max_salary"),
        "salary_currency": raw.get("job_salary_currency"),
        "salary_text": extract_salary_text(raw),
        "skills": extract_skills(title, description),
        "requirements": extract_requirements(description),
        "benefits": raw.get("job_benefits_strings") or raw.get("job_benefits") or [],
        # The real employer link — this powers "Apply on {publisher}".
        "source_url": raw.get("job_apply_link") or raw.get("job_google_link"),
        "publisher": raw.get("job_publisher"),
        "posted_at": _parse_datetime(
            raw.get("job_posted_at_datetime_utc") or raw.get("job_posted_at_timestamp")
        ),
        "raw": raw,
    }
