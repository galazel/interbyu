from pydantic import BaseModel, Field

from app.schemas.job_details import JobDetail


class ApplicantDetail(BaseModel):
    """Applicant metadata that accompanies a resume upload.

    The resume file itself is NOT part of this model. FastAPI cannot build a
    schema for an UploadFile nested inside a BaseModel, and multipart file
    parts must be declared as top-level route parameters.
    """

    applicant_name: str = Field(min_length=1, max_length=200)
    applicant_email: str = Field(min_length=3, max_length=320)
    job_applied_details: JobDetail
