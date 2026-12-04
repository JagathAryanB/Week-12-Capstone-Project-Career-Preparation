"""TaskFlow Pro FastAPI application entrypoint."""

from contextlib import asynccontextmanager
import time

from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from sqlalchemy import text

from api import analytics, auth, integrations, notifications, projects, tasks, ws
from models.base import SessionLocal, engine, init_db
from services.auth_service import seed_demo_data
from utils.config import get_settings
from utils.logging_config import configure_logging
from utils.rate_limiter import SecurityAndRateLimitMiddleware

START_TIME = time.monotonic()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize logging, create schema tables, and seed demo workspace on startup."""
    configure_logging()
    init_db()
    db = SessionLocal()
    try:
        seed_demo_data(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    """Application factory creating the configured FastAPI instance."""
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "TaskFlow Pro REST & WebSocket API: Kanban boards, Gantt timelines, "
            "team analytics, workflow automation, CSV/PDF exports, and ecosystem integrations."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(SecurityAndRateLimitMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router)
    app.include_router(projects.router)
    app.include_router(tasks.router)
    app.include_router(analytics.router)
    app.include_router(notifications.router)
    app.include_router(integrations.router)
    app.include_router(ws.router)

    @app.get("/health", tags=["Operations"])
    def health_check() -> dict:
        return {"status": "healthy", "service": settings.APP_NAME, "version": settings.APP_VERSION}

    @app.get("/ready", tags=["Operations"])
    def readiness_check() -> dict:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}

    @app.get("/metrics", tags=["Operations"])
    def prometheus_metrics() -> Response:
        uptime_seconds = round(time.monotonic() - START_TIME, 2)
        body = (
            "# HELP taskflow_uptime_seconds Application uptime in seconds\n"
            "# TYPE taskflow_uptime_seconds gauge\n"
            f"taskflow_uptime_seconds {uptime_seconds}\n"
        )
        return Response(content=body, media_type="text/plain; version=0.0.4")

    return app


app = create_app()

