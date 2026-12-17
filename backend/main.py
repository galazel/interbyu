import logging
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.graphs.resume.load_document import UnsupportedResumeFormat
from app.routers import interview, jobs, resume
from app.services.cache import close_cache
from app.helpers.speech import get_whisper

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
)

# These log full request bodies at DEBUG, which means entire resumes and
# prompts in the console. Keep them at INFO regardless of our debug flag.
for _noisy in ("groq", "httpx", "httpcore", "urllib3", "asyncio", "openai"):
    logging.getLogger(_noisy).setLevel(logging.INFO)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s (env=%s)", settings.app_name, settings.environment)
    if not settings.groq_api_key:
        logger.warning("GROQ_API_KEY is not set. AI endpoints will fail.")
    if not settings.qdrant_enabled:
        logger.info("Qdrant disabled. Resume indexing will be skipped.")
    if settings.demo_auth:
        logger.warning(
            "AUTH_MODE=demo. There is no sign-in: any browser presenting an "
            "X-Demo-Id header becomes that user. Do not use for real candidate data."
        )
    elif not settings.cognito_configured:
        logger.warning("Cognito is not configured. Protected endpoints return 503.")
    if not settings.jsearch_api_key:
        logger.warning("JSEARCH_API_KEY is not set. Serving sample job postings.")
    if not settings.redis_url:
        logger.info("Redis not configured. Job responses will not be cached.")
    # Download/load the speech model while the user prepares an interview,
    # instead of making their first recorded answer pay the cold-start cost.
    warmup = asyncio.create_task(asyncio.to_thread(get_whisper))
    def report_warmup(task: asyncio.Task) -> None:
        if task.cancelled():
            return
        if exc := task.exception():
            logger.error("Speech model warmup failed: %s", exc)

    warmup.add_done_callback(report_warmup)
    yield
    await close_cache()
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
    )

    # Catch unhandled errors *inside* the stack rather than with
    # @app.exception_handler(Exception): that handler runs in Starlette's
    # outermost ServerErrorMiddleware, so its response never passes back
    # through CORSMiddleware and the browser reports a 500 as a CORS failure.
    @app.middleware("http")
    async def catch_unhandled(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception:
            logger.exception(
                "Unhandled error on %s %s", request.method, request.url.path
            )
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "code": "INTERNAL_ERROR",
                    "detail": "An unexpected error occurred.",
                },
            )

    # Added last, so it is the outermost layer and every response — including
    # the 500 above — carries the CORS headers.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(jobs.router)
    app.include_router(resume.router)
    app.include_router(interview.router)

    @app.exception_handler(UnsupportedResumeFormat)
    async def unsupported_resume(request: Request, exc: UnsupportedResumeFormat):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"code": "UNSUPPORTED_RESUME", "detail": str(exc)},
        )

    @app.get("/healthz", tags=["ops"])
    async def healthz():
        return {
            "status": "ok",
            "environment": settings.environment,
            "llm_configured": bool(settings.groq_api_key),
            "vector_store": "enabled" if settings.qdrant_enabled else "disabled",
            "auth_mode": settings.auth_mode,
            "auth_ready": settings.auth_ready,
            "jobs": "live" if settings.jsearch_api_key else "sample",
        }

    return app


app = create_app()
