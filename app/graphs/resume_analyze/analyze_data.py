from langchain_core.messages import HumanMessage

from app.agents.resume_analyzer import resume_analyzer_agent
from app.graphs.resume_analyze.application_state import ApplicantState


def analyze_applicant_detail(state: ApplicantState):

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

    return {
        "is_qualified": analysis.qualified | "NOT_QUALIFIED"
    }