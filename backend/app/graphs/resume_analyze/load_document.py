import tempfile

from fastapi import UploadFile
from langchain_community.document_loaders import PyPDFLoader

from app.graphs.resume_analyze.application_state import ApplicantState


async def load_document(state: ApplicantState):
    resume: UploadFile = state["applicant"].resume

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp:
        temp.write(await resume.read())
        path = temp.name

    loader = PyPDFLoader(path)

    return {
        "documents": loader.load()
    }