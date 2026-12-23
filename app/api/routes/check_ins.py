"""FastAPI route handlers for idempotent daily check-ins."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.core.clock import today_local
from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.daily_check_in import (
    DailyCheckInDateUpsert,
    DailyCheckInRead,
    DailyCheckInUpsert,
)
from app.services import checkin_service

router = APIRouter(prefix="/check-ins", tags=["Check-Ins"])


@router.put(
    "",
    summary="Upsert a daily check-in",
    description=(
        "Idempotently create or update the daily check-in keyed on log_date. "
        "When log_date is omitted, the current local calendar date is used."
    ),
    response_model=DailyCheckInRead,
    responses={
        422: {"model": ErrorResponse, "description": "Validation error."},
    },
)
def upsert_check_in(
    payload: DailyCheckInUpsert,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DailyCheckInRead:
    """Upsert a daily check-in for payload.log_date or the current local date."""
    entry = checkin_service.upsert_check_in(
        db,
        payload=payload,
        settings=settings,
        log_date=payload.log_date,
    )
    return DailyCheckInRead.model_validate(entry)


@router.get(
    "",
    summary="List daily check-ins",
    description=(
        "List daily check-ins ordered by log_date descending, optionally filtered by date range."
    ),
    response_model=list[DailyCheckInRead],
    responses={
        422: {"model": ErrorResponse, "description": "Invalid date or inverted date range."},
    },
)
def list_check_ins(
    db: Annotated[Session, Depends(get_db)],
    start_date: Annotated[
        date | None, Query(description="Inclusive start date (YYYY-MM-DD).")
    ] = None,
    end_date: Annotated[date | None, Query(description="Inclusive end date (YYYY-MM-DD).")] = None,
) -> list[DailyCheckInRead]:
    """Return daily check-ins within optional inclusive date bounds."""
    entries = checkin_service.list_check_ins(db, start_date=start_date, end_date=end_date)
    return [DailyCheckInRead.model_validate(entry) for entry in entries]


@router.get(
    "/today",
    summary="Get today's daily check-in",
    description="Retrieve the daily check-in for the current local calendar date.",
    response_model=DailyCheckInRead,
    responses={
        404: {"model": ErrorResponse, "description": "No check-in recorded for today."},
    },
)
def get_today_check_in(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DailyCheckInRead:
    """Return today's local daily check-in or 404."""
    entry = checkin_service.get_check_in(db, today_local(settings))
    return DailyCheckInRead.model_validate(entry)


@router.put(
    "/{log_date}",
    summary="Upsert a daily check-in for a specific date",
    description=(
        "Idempotently create or update the daily check-in for an explicit local date (YYYY-MM-DD)."
    ),
    response_model=DailyCheckInRead,
    responses={
        422: {"model": ErrorResponse, "description": "Validation error."},
    },
)
def upsert_check_in_for_date(
    log_date: Annotated[date, Path(description="Local calendar date in YYYY-MM-DD format.")],
    payload: DailyCheckInDateUpsert,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> DailyCheckInRead:
    """Upsert a daily check-in for an explicit path log_date."""
    entry = checkin_service.upsert_check_in(
        db,
        payload=payload,
        settings=settings,
        log_date=log_date,
    )
    return DailyCheckInRead.model_validate(entry)


@router.get(
    "/{log_date}",
    summary="Get daily check-in by date",
    description="Retrieve the daily check-in for a specific local calendar date (YYYY-MM-DD).",
    response_model=DailyCheckInRead,
    responses={
        404: {"model": ErrorResponse, "description": "No check-in recorded for date."},
        422: {"model": ErrorResponse, "description": "Invalid date format."},
    },
)
def get_check_in_for_date(
    log_date: Annotated[date, Path(description="Local calendar date in YYYY-MM-DD format.")],
    db: Annotated[Session, Depends(get_db)],
) -> DailyCheckInRead:
    """Return the daily check-in for log_date or 404."""
    entry = checkin_service.get_check_in(db, log_date)
    return DailyCheckInRead.model_validate(entry)
