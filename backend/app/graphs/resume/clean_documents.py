from app.graphs.resume.resume_state import ResumeState


def clean_documents(state: ResumeState) -> dict:
    cleaned = []

    for document in state["documents"]:
        document.page_content = " ".join(document.page_content.split())
        cleaned.append(document)

    return {"documents": cleaned}
