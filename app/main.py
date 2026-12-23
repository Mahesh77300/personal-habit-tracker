"""FastAPI application factory for the 2027 Personal Habit Tracker API."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.api.routes import health
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestIDMiddleware
from app.db.session import SessionLocal
from app.services.seed_service import seed_starter_habits


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Configure structured logging and optionally seed starter habits on startup."""
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)
    if settings.SEED_ON_STARTUP:
        with SessionLocal() as db:
            seed_starter_habits(db)
    yield


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)

    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "API-first backend for tracking daily habits across five core pillars: "
            "Sleep, Sunlight, Food/Hydration, Skin, and Movement."
        ),
        lifespan=lifespan,
    )
    application.add_middleware(RequestIDMiddleware)
    register_exception_handlers(application)
    application.include_router(health.router)
    application.include_router(api_router)
    return application


app = create_app()
