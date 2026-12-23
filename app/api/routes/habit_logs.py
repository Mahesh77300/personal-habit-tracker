"""FastAPI route handlers for idempotent daily habit logs."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.schemas.common import ErrorResponse
from app.schemas.habit_log import HabitLogDateUpsert, HabitLogRead, HabitLogUpsert
from app.services import log_service

router = APIRouter(prefix="/habits/{habit_id}/logs", tags=["Habit Logs"])


@router.put(
    "",
    summary="Upsert a habit log",
    description=(
        "Idempotently create or update a daily log keyed on (habit_id, log_date). "
        "When log_date is omitted, the current local calendar date is used."
    ),
    response_model=HabitLogRead,
    responses={
        404: {"model": ErrorResponse, "description": "Habit not found."},
        422: {"model": ErrorResponse, "description": "Validation or tracking-type mismatch error."},
    },
)
def upsert_habit_log(
    habit_id: Annotated[int, Path(ge=1, description="Unique habit identifier.")],
    payload: HabitLogUpsert,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> HabitLogRead:
    """Upsert a habit log using payload.log_date or the current local date."""
    entry = log_service.upsert_habit_log(
        db,
        habit_id=habit_id,
        payload=payload,
        settings=settings,
        log_date=payload.log_date,
    )
    return HabitLogRead.model_validate(entry)


@router.put(
    "/{log_date}",
    summary="Upsert a habit log for a specific date",
    description=(
        "Idempotently create or update a daily log for an explicit local date (YYYY-MM-DD)."
    ),
    response_model=HabitLogRead,
    responses={
        404: {"model": ErrorResponse, "description": "Habit not found."},
        422: {"model": ErrorResponse, "description": "Validation or tracking-type mismatch error."},
    },
)
def upsert_habit_log_for_date(
    habit_id: Annotated[int, Path(ge=1, description="Unique habit identifier.")],
    log_date: Annotated[date, Path(description="Local calendar date in YYYY-MM-DD format.")],
    payload: HabitLogDateUpsert,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> HabitLogRead:
    """Upsert a habit log for an explicit path log_date."""
    entry = log_service.upsert_habit_log(
        db,
        habit_id=habit_id,
        payload=payload,
        settings=settings,
        log_date=log_date,
    )
    return HabitLogRead.model_validate(entry)


@router.get(
    "",
    summary="List logs for a habit",
    description=(
        "Return habit logs ordered by log_date descending, optionally filtered by date range."
    ),
    response_model=list[HabitLogRead],
    responses={
        404: {"model": ErrorResponse, "description": "Habit not found."},
        422: {"model": ErrorResponse, "description": "Invalid date or inverted date range."},
    },
)
def list_habit_logs(
    habit_id: Annotated[int, Path(ge=1, description="Unique habit identifier.")],
    db: Annotated[Session, Depends(get_db)],
    start_date: Annotated[
        date | None, Query(description="Inclusive start date (YYYY-MM-DD).")
    ] = None,
    end_date: Annotated[date | None, Query(description="Inclusive end date (YYYY-MM-DD).")] = None,
) -> list[HabitLogRead]:
    """List habit logs within optional date bounds."""
    entries = log_service.list_habit_logs(
        db,
        habit_id=habit_id,
        start_date=start_date,
        end_date=end_date,
    )
    return [HabitLogRead.model_validate(entry) for entry in entries]
