from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import settings
from app.graphs.resume.resume_state import ResumeState


def split_document(state: ResumeState) -> dict:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )

    chunks = splitter.split_documents(state["documents"])

    return {"chunks": chunks}
