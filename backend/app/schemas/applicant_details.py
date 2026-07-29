from fastapi import UploadFile, File
from pydantic import BaseModel

from app.schemas.job_details import JobDetail

class ApplicantDetail(BaseModel):
    applicant_name : str
    applicant_email : str
    resume: UploadFile = File(...)
    job_applied_details: JobDetail
