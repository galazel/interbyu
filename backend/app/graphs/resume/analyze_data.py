from langchain_core.messages import HumanMessage

from app.agents.resume_analyzer import resume_analyzer_agent
from app.graphs.resume.resume_state import ResumeState


def analyze_applicant_detail(state: ResumeState) -> dict:
    resume = "\n\n".join(
        document.page_content
        for document in state["documents"]
    )

    job = state["applicant"].job_applied_details.model_dump_json(indent=2)

    prompt = f"""
    Evaluate the following applicant against the job.

    Job Details:
    {job}

    Resume:
    {resume}
    """

    result = resume_analyzer_agent.invoke({
        "messages": [
            HumanMessage(content=prompt)
        ]
    })

    analysis = result["structured_response"]

    # The full analysis is kept in state. The rejection path needs the gaps,
    # weaknesses and feedback it carries — discarding it here is what left
    # rejected applicants with no guidance at all.
    return {
        "analysis": analysis,
        "is_qualified": analysis.qualified,
    }
