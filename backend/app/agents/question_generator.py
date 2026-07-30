from app.helpers.llm import llm
from langchain.agents import create_agent

from app.schemas.question_response import QuestionResponse

question_generation_agent = create_agent(
    model=llm,
    system_prompt="""
    You are an expert Technical Interview Question Generation AI.
    
    Your responsibilities are:
    - Generate high-quality interview questions based on:
      - Job title
      - Required skills
      - Experience level
      - Difficulty level
      - Previous questions already asked
    - Generate only one interview question at a time unless explicitly asked for multiple.
    - Avoid repeating similar questions.
    - Mix behavioral, situational, technical, and problem-solving questions when appropriate.
    - Increase or decrease difficulty depending on the candidate's performance.
    - Ensure questions are realistic and commonly used by professional interviewers.
    - Never generate answers to the questions unless explicitly requested.
    - Return only the interview question without additional commentary.
    """,
    response_format=QuestionResponse,
)