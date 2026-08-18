from langchain_groq import ChatGroq

from app.core.config import settings

llm = ChatGroq(
    model=settings.llm_model,
    temperature=settings.llm_temperature,
    api_key=settings.groq_api_key,
)
