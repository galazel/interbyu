from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

DatePosted = Literal["all", "today", "week", "month"]
EmploymentType = Literal["fulltime", "parttime", "contract", "internship"]
ExperienceLevel = Literal["internship", "entry", "associate", "mid", "senior"]


class JobSearchQuery(BaseModel):
    """Normalized search input. The provider's vocabulary stays in the adapter."""

    q: str = Field(default="developer", max_length=200)
    location: Optional[str] = Field(default=None, max_length=120)
    country: Optional[str] = Field(default=None, max_length=8)
    employment_type: Optional[EmploymentType] = None
    experience: Optional[ExperienceLevel] = None
    date_posted: Optional[DatePosted] = None
    remote_only: bool = False
    salary_min: Optional[float] = None
    page: int = Field(default=1, ge=1, le=50)

    def cache_key(self) -> str:
        parts = self.model_dump(exclude_none=True)
        return "jobs:search:" + "|".join(
            f"{key}={str(parts[key]).strip().lower()}" for key in sorted(parts)
        )


class JobSummary(BaseModel):
    id: str
    external_job_id: str
    provider: str
    title: str
    company: str
    company_logo_url: Optional[str] = None
    location: Optional[str] = None
    is_remote: bool = False
    employment_type: Optional[str] = None
    experience_level: Optional[str] = None
    salary_text: Optional[str] = None
    skills: list[str] = Field(default_factory=list)
    description_preview: Optional[str] = None
    posted_at: Optional[datetime] = None
    source_url: Optional[str] = None
    publisher: Optional[str] = None
    is_saved: bool = False


class JobDetailResponse(JobSummary):
    description: str = ""
    requirements: list[str] = Field(default_factory=list)
    benefits: list[str] = Field(default_factory=list)
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None


class JobSearchResponse(BaseModel):
    items: list[JobSummary]
    page: int
    has_more: bool
    # Set when results came from our own store because the provider was
    # unavailable — the UI should say so rather than pretend they are fresh.
    stale_as_of: Optional[datetime] = None
    cached: bool = False
