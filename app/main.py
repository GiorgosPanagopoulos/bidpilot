import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routers import analytics, auth, awards, companies, drafts, matches, tenders
from app.core.exceptions import BidPilotError, bidpilot_exception_handler
from app.core.logging import configure_logging
from app.core.observability import init_sentry
from app.core.settings import settings
from app.ingestion.scheduler import start_scheduler, stop_scheduler
from app.repositories.demo_usage import ensure_demo_indexes
from app.repositories.mongo import close_client, get_client
from app.repositories.users import ensure_user_indexes
from app.vectorstore.tender_docs import ensure_chunk_index

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    try:
        await ensure_user_indexes()
        await ensure_demo_indexes()
        await ensure_chunk_index()
    except Exception as exc:
        # A Mongo hiccup on cold start shouldn't keep the app down; indexes already exist after first boot.
        logger.warning("index setup failed: %s", exc)
    if settings.scheduler_enabled:
        start_scheduler()
    yield
    stop_scheduler()
    await close_client()


init_sentry()

app = FastAPI(title="BidPilot", version="0.1.0", lifespan=lifespan)

app.add_exception_handler(BidPilotError, bidpilot_exception_handler)  # type: ignore[arg-type]

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    # Bearer tokens only, no cookies.
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(companies.router)
app.include_router(tenders.router)
app.include_router(matches.router)
app.include_router(drafts.router)
app.include_router(awards.router)
app.include_router(analytics.router)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/health/ready")
async def health_ready() -> JSONResponse:
    try:
        await get_client().admin.command("ping")
    except Exception as exc:
        logger.warning("readiness: mongo ping failed: %s", exc)
        return JSONResponse({"status": "unavailable", "mongo": "error"}, status_code=503)
    return JSONResponse({"status": "ok", "mongo": "ok"})
