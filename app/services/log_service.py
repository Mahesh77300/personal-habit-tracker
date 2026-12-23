"""Business logic for strict tracking-type validation and idempotent HabitLog upserts."""

from datetime import date, time

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.clock import today_local
from app.core.config import Settings
from app.core.exceptions import DomainValidationError
from app.models.enums import TrackingType
from app.models.habit import Habit
from app.models.habit_log import HabitLog
from app.schemas.habit_log import HabitLogDateUpsert
from app.services import habit_service


def _resolve_log_values(
    habit: Habit,
    payload: HabitLogDateUpsert,
) -> tuple[bool, float | None, time | None]:
    """Validate payload fields against the habit's tracking type and resolve completion."""
    if habit.tracking_type is TrackingType.BOOLEAN:
        if payload.value_numeric is not None:
            raise DomainValidationError("Boolean habits do not accept value_numeric.")
        if payload.value_time is not None:
            raise DomainValidationError("Boolean habits do not accept value_time.")
        if payload.is_completed is None:
            raise DomainValidationError("Boolean habits require is_completed to be true or false.")
        return payload.is_completed, None, None

    if habit.tracking_type is TrackingType.COUNTER:
        if payload.value_time is not None:
            raise DomainValidationError("Counter habits do not accept value_time.")
        if payload.value_numeric is None:
            raise DomainValidationError(
                "Counter habits require value_numeric (non-negative number)."
            )
        if payload.is_completed is not None:
            is_completed = payload.is_completed
        elif habit.target_value is not None:
            is_completed = payload.value_numeric >= habit.target_value
        else:
            is_completed = payload.value_numeric > 0
        return is_completed, payload.value_numeric, None

    # TrackingType.TIME
    if payload.value_numeric is not None:
        raise DomainValidationError("Time habits do not accept value_numeric.")
    if payload.value_time is None and payload.is_completed is not False:
        raise DomainValidationError(
            "Time habits require value_time in HH:MM format unless is_completed is false."
        )
    is_completed = (
        payload.is_completed if payload.is_completed is not None else payload.value_time is not None
    )
    return is_completed, None, payload.value_time


def _apply_log_fields(
    entry: HabitLog,
    *,
    is_completed: bool,
    value_numeric: float | None,
    value_time: time | None,
    note: str | None,
) -> None:
    entry.is_completed = is_completed
    entry.value_numeric = value_numeric
    entry.value_time = value_time
    entry.note = note


def upsert_habit_log(
    db: Session,
    *,
    habit_id: int,
    payload: HabitLogDateUpsert,
    settings: Settings,
    log_date: date | None = None,
) -> HabitLog:
    """Idempotently create or update the unique log row for (habit_id, log_date)."""
    habit = habit_service.get_habit(db, habit_id)
    resolved_date = log_date if log_date is not None else today_local(settings)
    is_completed, value_numeric, value_time = _resolve_log_values(habit, payload)

    stmt = select(HabitLog).where(
        HabitLog.habit_id == habit.id,
        HabitLog.log_date == resolved_date,
    )
    existing = db.scalar(stmt)
    if existing is not None:
        _apply_log_fields(
            existing,
            is_completed=is_completed,
            value_numeric=value_numeric,
            value_time=value_time,
            note=payload.note,
        )
        db.commit()
        db.refresh(existing)
        return existing

    entry = HabitLog(
        habit_id=habit.id,
        log_date=resolved_date,
        is_completed=is_completed,
        value_numeric=value_numeric,
        value_time=value_time,
        note=payload.note,
    )
    db.add(entry)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = db.scalar(stmt)
        if existing is None:
            raise
        _apply_log_fields(
            existing,
            is_completed=is_completed,
            value_numeric=value_numeric,
            value_time=value_time,
            note=payload.note,
        )
        db.commit()
        db.refresh(existing)
        return existing

    db.refresh(entry)
    return entry


def list_habit_logs(
    db: Session,
    *,
    habit_id: int,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[HabitLog]:
    """List logs for a habit ordered by log_date DESC with optional date range bounds."""
    habit_service.get_habit(db, habit_id)
    if start_date is not None and end_date is not None and start_date > end_date:
        raise DomainValidationError("start_date cannot be later than end_date.")

    stmt = select(HabitLog).where(HabitLog.habit_id == habit_id)
    if start_date is not None:
        stmt = stmt.where(HabitLog.log_date >= start_date)
    if end_date is not None:
        stmt = stmt.where(HabitLog.log_date <= end_date)
    stmt = stmt.order_by(HabitLog.log_date.desc())
    return list(db.scalars(stmt).all())
