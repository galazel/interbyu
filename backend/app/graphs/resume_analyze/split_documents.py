from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.graphs.resume_analyze.application_state import ApplicantState


def split_document(state: ApplicantState):

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    chunks = splitter.split_documents(
        state["documents"]
    )

    return {
        "chunks": chunks
    }