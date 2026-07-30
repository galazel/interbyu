from pydantic import BaseModel

class QuestionResponse(BaseModel):
    questions: list[str]