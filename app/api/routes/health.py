"""Health check endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.clock import timezone_label, today_local
from app.core.config import Settings, get_settings
from app.schemas.common import HealthResponse

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    summary="Service health check",
    description="Confirm the API is reachable and report the active local timezone and date.",
    response_model=HealthResponse,
)
def health_check(settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    """Return service status alongside the resolved local timezone and calendar date."""
    return HealthResponse(
        status="ok",
        timezone=timezone_label(settings.TIMEZONE),
        today_local=today_local(settings),
    )
