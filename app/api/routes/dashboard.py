"""FastAPI route handler for the daily Dashboard summary."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.dashboard import DashboardSummary
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get(
    "",
    summary="Get daily dashboard summary",
    description=(
        "Return active habits with daily log status, daily check-in, current streaks "
        "(with today-unlogged grace period), inclusive 7-day completion percentages, "
        "and chronological wake-time trend with circular averaging."
    ),
    response_model=DashboardSummary,
    responses={
        422: {"model": ErrorResponse, "description": "Invalid date format."},
    },
)
def get_dashboard(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    target_date: Annotated[
        date | None,
        Query(
            alias="date",
            description="Target local calendar date (YYYY-MM-DD); defaults to today.",
        ),
    ] = None,
) -> DashboardSummary:
    """Return the aggregated dashboard summary for the requested local date."""
    return dashboard_service.get_dashboard_summary(
        db,
        settings=settings,
        target_date=target_date,
    )
