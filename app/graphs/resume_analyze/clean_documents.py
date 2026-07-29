from app.graphs.resume_analyze.application_state import ApplicantState


def clean_documents(state: ApplicantState):

    cleaned = []

    for doc in state["documents"]:
        text = doc.page_content
        text = text.replace("\n", " ")
        text = " ".join(text.split())
        doc.page_content = text
        cleaned.append(doc)

    return {
        "documents": cleaned
    }