"""Pydantic v2 schemas for idempotent DailyCheckIn operations."""

from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import TimeStr
from app.schemas.habit import _strip_optional

WellnessScore = Annotated[int, Field(ge=1, le=5, strict=True)]


class DailyCheckInDateUpsert(BaseModel):
    """Payload for upserting a daily check-in when log_date is supplied in the URL path."""

    model_config = ConfigDict(extra="forbid")

    wake_time: TimeStr = Field(..., description="Local wake time in HH:MM format.")
    sleep_time: TimeStr = Field(..., description="Local sleep/bedtime in HH:MM format.")
    energy_score: WellnessScore = Field(..., description="Subjective energy score (1 to 5).")
    skin_score: WellnessScore = Field(..., description="Subjective skin score (1 to 5).")
    note: str | None = Field(default=None, max_length=1000)

    @field_validator("note", mode="before")
    @classmethod
    def strip_note(cls, value: object) -> object:
        return _strip_optional(value)


class DailyCheckInUpsert(DailyCheckInDateUpsert):
    """Payload for upserting a daily check-in with optional local calendar log_date."""

    log_date: date | None = Field(
        default=None,
        description="Local calendar date (YYYY-MM-DD); defaults to today in local timezone.",
    )


class DailyCheckInRead(BaseModel):
    """Serialized representation of a daily check-in."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    log_date: date
    wake_time: TimeStr
    sleep_time: TimeStr
    energy_score: int
    skin_score: int
    note: str | None
    created_at: datetime
    updated_at: datetime
