"""Shared Pydantic v2 types and common API response models."""

import re
from datetime import date, time
from typing import Annotated

from pydantic import BaseModel, ConfigDict, PlainSerializer, PlainValidator

_TIME_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")


def _validate_time_hhmm(value: object) -> time:
    """Validate and convert strict 24-hour 'HH:MM' strings (or time objects) to time."""
    if isinstance(value, time):
        if value.tzinfo is not None:
            raise ValueError("Time values must be naive local clock times in HH:MM format.")
        return time(hour=value.hour, minute=value.minute)
    if isinstance(value, str):
        stripped = value.strip()
        if not _TIME_RE.match(stripped):
            raise ValueError("Time must use strict 24-hour HH:MM format (00:00 to 23:59).")
        hour_str, minute_str = stripped.split(":", 1)
        return time(hour=int(hour_str), minute=int(minute_str))
    raise ValueError("Time must be a string in strict 24-hour HH:MM format.")


def _serialize_time_hhmm(value: time) -> str:
    """Serialize a clock time strictly as 'HH:MM'."""
    return value.strftime("%H:%M")


TimeStr = Annotated[
    time,
    PlainValidator(_validate_time_hhmm),
    PlainSerializer(_serialize_time_hhmm, return_type=str, when_used="json"),
]


class ErrorResponse(BaseModel):
    """Standardized error envelope returned by all exception handlers."""

    model_config = ConfigDict(from_attributes=True)

    detail: str


class HealthResponse(BaseModel):
    """Lightweight health check payload."""

    model_config = ConfigDict(from_attributes=True)

    status: str
    timezone: str
    today_local: date
