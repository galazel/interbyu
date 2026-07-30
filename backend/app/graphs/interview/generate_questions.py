from langchain_core.messages import HumanMessage

from app.agents.question_generator import question_generation_agent
from app.graphs.resume.resume_state import ApplicantState


def generate_questions(state: ApplicantState):
    job = state["applicant"].job_applied_details

    result = question_generation_agent.invoke({
        "messages": [
            HumanMessage(
                content=f"""
            Generate interview questions for the following job.
            
            Job Title: {job.job_title}
            Company: {job.employer_name}
            Employment Type: {job.employment_type}
            Experience Required: {job.experience_required}
            Education Required: {job.education_required}
            
            Job Description:
            {job.job_description}
            
            Required Skills:
            {", ".join(job.required_skills)}
            
            Preferred Skills:
            {", ".join(job.preferred_skills)}
            
            Responsibilities:
            {chr(10).join(job.responsibilities)}
            
            Qualifications:
            {chr(10).join(job.qualifications)}
            
            Candidate Resume:
            {state["retrieved_documents"]}
            """
            )
        ]
    })

    return {
        "questions": result["structured_response"].questions
    }