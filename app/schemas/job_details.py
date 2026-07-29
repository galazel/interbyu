from typing import List, Optional

from pydantic import BaseModel


class JobDetail(BaseModel):
    job_id: str
    job_title: str
    employer_name: str

    job_description: str

    employment_type: Optional[str] = None
    job_city: Optional[str] = None
    job_state: Optional[str] = None
    job_country: Optional[str] = None

    experience_required: Optional[str] = None
    education_required: Optional[str] = None

    required_skills: List[str] = []
    preferred_skills: List[str] = []

    responsibilities: List[str] = []
    qualifications: List[str] = []

    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None

    remote: Optional[bool] = None

    company_website: Optional[str] = None
    apply_link: Optional[str] = None