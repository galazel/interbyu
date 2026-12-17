from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> backend/
BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_name: str = "Interbyu API"
    environment: str = "local"
    debug: bool = True

    # CORS
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # Database
    database_url: str = "postgresql+asyncpg://interbyu:interbyu@localhost:5432/interbyu"

    @field_validator("database_url")
    @classmethod
    def use_asyncpg(cls, value: str) -> str:
        if value.startswith("postgresql://"):
            return value.replace("postgresql://", "postgresql+asyncpg://", 1)
        if value.startswith("postgres://"):
            return value.replace("postgres://", "postgresql+asyncpg://", 1)
        return value

    # Identity.
    #
    # "cognito" — real accounts. Protected routes return 503 until the Cognito
    #   settings below are filled in. There is deliberately no password bypass.
    # "demo" — no sign-in at all. The browser presents an opaque id it generated
    #   itself and the server resolves it to a durable anonymous user. Each
    #   browser still gets its own resumes and interview history, so demo users
    #   cannot read each other's data, but anyone holding the id is that user.
    #   Suitable for a demo deployment; not for real candidate data.
    auth_mode: Literal["cognito", "demo"] = "cognito"

    # Amazon Cognito.
    cognito_region: str | None = None
    cognito_user_pool_id: str | None = None
    cognito_client_id: str | None = None
    jwks_cache_seconds: int = 3600

    # Redis cache (optional; the job service degrades without it)
    redis_url: str | None = None
    job_search_cache_seconds: int = 900
    job_detail_cache_seconds: int = 21600

    # JSearch / job provider
    jsearch_api_key: str | None = None
    jsearch_base_url: str = "https://api.openwebninja.com/jsearch"
    jsearch_timeout_seconds: float = 8.0
    jsearch_max_retries: int = 3

    # LLM
    groq_api_key: str | None = None
    # Groq decommissioned llama-3.3-70b-versatile; it now 404s as model_not_found.
    # This model supports the tool calling the agents' response_format needs.
    llm_model: str = "openai/gpt-oss-120b"
    llm_temperature: float = 0.2

    # Embeddings
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Qdrant
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    qdrant_collection: str = "resumes"
    # Screening works without a vector store; indexing is skipped when disabled.
    qdrant_enabled: bool = False

    # Resume ingestion
    max_resume_bytes: int = 10 * 1024 * 1024
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Interview
    interview_question_count: int = 6
    # Below this many answered questions, an attempt is not scored — a
    # one-answer "interview" has no meaningful overall score.
    interview_min_answers_to_score: int = 1

    # Speech
    max_audio_bytes: int = 25 * 1024 * 1024
    whisper_model: str = "small"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"

    @property
    def demo_auth(self) -> bool:
        return self.auth_mode == "demo"

    @property
    def cognito_configured(self) -> bool:
        return bool(
            self.cognito_region and self.cognito_user_pool_id and self.cognito_client_id
        )

    @property
    def auth_ready(self) -> bool:
        """Whether protected routes can serve anyone at all."""
        return self.demo_auth or self.cognito_configured

    @property
    def cognito_issuer(self) -> str:
        return (
            f"https://cognito-idp.{self.cognito_region}.amazonaws.com/"
            f"{self.cognito_user_pool_id}"
        )

    @property
    def cognito_jwks_url(self) -> str:
        return f"{self.cognito_issuer}/.well-known/jwks.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
