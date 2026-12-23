"""Business logic for idempotent DailyCheckIn operations."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.clock import today_local
from app.core.config import Settings
from app.core.exceptions import DomainValidationError, NotFoundError
from app.models.daily_check_in import DailyCheckIn
from app.schemas.daily_check_in import DailyCheckInDateUpsert


def _apply_checkin_fields(entry: DailyCheckIn, payload: DailyCheckInDateUpsert) -> None:
    entry.wake_time = payload.wake_time
    entry.sleep_time = payload.sleep_time
    entry.energy_score = payload.energy_score
    entry.skin_score = payload.skin_score
    entry.note = payload.note


def upsert_check_in(
    db: Session,
    *,
    payload: DailyCheckInDateUpsert,
    settings: Settings,
    log_date: date | None = None,
) -> DailyCheckIn:
    """Idempotently create or update the unique daily check-in for log_date."""
    resolved_date = log_date if log_date is not None else today_local(settings)
    stmt = select(DailyCheckIn).where(DailyCheckIn.log_date == resolved_date)
    existing = db.scalar(stmt)
    if existing is not None:
        _apply_checkin_fields(existing, payload)
        db.commit()
        db.refresh(existing)
        return existing

    entry = DailyCheckIn(
        log_date=resolved_date,
        wake_time=payload.wake_time,
        sleep_time=payload.sleep_time,
        energy_score=payload.energy_score,
        skin_score=payload.skin_score,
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
        _apply_checkin_fields(existing, payload)
        db.commit()
        db.refresh(existing)
        return existing

    db.refresh(entry)
    return entry


def get_check_in(db: Session, log_date: date) -> DailyCheckIn:
    """Fetch a daily check-in for log_date or raise NotFoundError."""
    entry = db.scalar(select(DailyCheckIn).where(DailyCheckIn.log_date == log_date))
    if entry is None:
        raise NotFoundError(f"No daily check-in found for {log_date.isoformat()}.")
    return entry


def list_check_ins(
    db: Session,
    *,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[DailyCheckIn]:
    """List daily check-ins ordered by log_date DESC with optional date range bounds."""
    if start_date is not None and end_date is not None and start_date > end_date:
        raise DomainValidationError("start_date cannot be later than end_date.")

    stmt = select(DailyCheckIn)
    if start_date is not None:
        stmt = stmt.where(DailyCheckIn.log_date >= start_date)
    if end_date is not None:
        stmt = stmt.where(DailyCheckIn.log_date <= end_date)
    stmt = stmt.order_by(DailyCheckIn.log_date.desc())
    return list(db.scalars(stmt).all())
