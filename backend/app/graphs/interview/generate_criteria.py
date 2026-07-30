from langchain_core.messages import HumanMessage

from app.agents.criteria_generator import criteria_generation_agent
from app.graphs.resume.resume_state import ApplicantState


def generate_criteria(state: ApplicantState):
    job = state["applicant"].job_applied_details
    questions = state["questions"].questions

    question_list = "\n".join(
        f"{index + 1}. {question.question if hasattr(question, 'question') else question}"
        for index, question in enumerate(questions)
    )

    prompt = f"""
    You are provided with the details of a job position and the interview questions that have already been generated for the applicant.
    
    ==================================================
    JOB DETAILS
    ==================================================
    
    Job Title:
    {job.job_title}
    
    Company:
    {job.employer_name}
    
    Employment Type:
    {job.employment_type or "Not specified"}
    
    Experience Required:
    {job.experience_required or "Not specified"}
    
    Education Required:
    {job.education_required or "Not specified"}
    
    Location:
    {", ".join(filter(None, [job.job_city, job.job_state, job.job_country])) or "Not specified"}
    
    Remote:
    {"Yes" if job.remote else "No" if job.remote is not None else "Not specified"}
    
    Job Description:
    {job.job_description}
    
    Required Skills:
    {chr(10).join(f"- {skill}" for skill in job.required_skills) or "- None"}
    
    Preferred Skills:
    {chr(10).join(f"- {skill}" for skill in job.preferred_skills) or "- None"}
    
    Responsibilities:
    {chr(10).join(f"- {item}" for item in job.responsibilities) or "- None"}
    
    Qualifications:
    {chr(10).join(f"- {item}" for item in job.qualifications) or "- None"}
    
    ==================================================
    INTERVIEW QUESTIONS
    ==================================================
    
    {question_list}
    
    ==================================================
    OBJECTIVE
    ==================================================
    
    Generate a comprehensive interview evaluation rubric that will later be used by an AI evaluator to assess the applicant's responses.
    
    The evaluation criteria should:
    
    - Be tailored specifically to this job.
    - Align with the interview questions.
    - Reflect the required skills and responsibilities.
    - Cover both technical and soft skills where appropriate.
    - Be objective and measurable.
    - Avoid duplicate or overlapping criteria.
    - Prioritize the competencies that are most critical for success in this role.
    - Assign weights based on the importance of each competency.
    - Ensure the total weight equals exactly 100.
    
    The generated rubric should enable another AI evaluator to consistently and fairly score the applicant's responses.
    
    Return only the structured CriteriaResponse.
    """

    result = criteria_generation_agent.invoke(
        {
            "messages": [
                HumanMessage(content=prompt)
            ]
        }
    )

    return {
        "criteria": result["structured_response"]
    }