from app.graphs.resume_analyze.application_state import ApplicantState


def retrieve(state: ApplicantState):

    retriever = state["vectorstore"].as_retriever(
        search_kwargs={"k": 5}
    )

    query = f"""
    Applicant Name: {state["applicant"].applicant_name}
    Applicant Email: {state["applicant"].applicant_email}

    Find all resume sections related to this applicant, including
    personal information, skills, education, work experience,
    projects, and other details.
    """

    docs = retriever.invoke(query)

    return {
        "retrieved_documents": docs
    }