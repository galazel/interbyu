from typing import Literal

from pydantic import BaseModel, Field


class GeneratedQuestion(BaseModel):
    question: str = Field(description="The interview question, asked verbatim.")

    kind: Literal["behavioral", "technical", "situational", "general"] = Field(
        default="general",
        description="What the question is probing for.",
    )


class QuestionResponse(BaseModel):
    """Kept flat and shallow on purpose.

    Groq's server-side schema validation rejects deeply nested structured
    outputs, so this is one list of two-field objects and nothing more.
    """

    questions: list[GeneratedQuestion]
