"""Pydantic v2 schemas for idempotent HabitLog operations."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import TimeStr
from app.schemas.habit import FiniteNonNegFloat, _strip_optional


class HabitLogDateUpsert(BaseModel):
    """Payload for upserting a habit log when log_date is supplied in the URL path."""

    model_config = ConfigDict(extra="forbid")

    is_completed: bool | None = Field(
        default=None,
        description="Required for boolean habits; auto-derived if omitted for counter/time habits.",
    )
    value_numeric: FiniteNonNegFloat | None = Field(
        default=None,
        description="Non-negative numeric count for counter habits only.",
    )
    value_time: TimeStr | None = Field(
        default=None,
        description="Clock time in strict HH:MM format for time habits only.",
    )
    note: str | None = Field(default=None, max_length=500)

    @field_validator("note", mode="before")
    @classmethod
    def strip_note(cls, value: object) -> object:
        return _strip_optional(value)


class HabitLogUpsert(HabitLogDateUpsert):
    """Payload for upserting a habit log with optional local calendar log_date."""

    log_date: date | None = Field(
        default=None,
        description="Local calendar date (YYYY-MM-DD); defaults to today in local timezone.",
    )


class HabitLogRead(BaseModel):
    """Serialized representation of a habit log entry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    habit_id: int
    log_date: date
    is_completed: bool
    value_numeric: float | None
    value_time: TimeStr | None
    note: str | None
    created_at: datetime
    updated_at: datetime
