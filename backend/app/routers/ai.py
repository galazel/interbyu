from fastapi import APIRouter

from app.graphs.resume_analyze.workflow import graph as resume_analyze_graph
from app.schemas.applicant_details import ApplicantDetail

router = APIRouter(
    prefix="/ai",
    tags=["ai"],
)

@router.get("/upload")
def upload_resume(data: ApplicantDetail):
    return resume_analyze_graph.ainvoke({
        "applicant": data,
    })
