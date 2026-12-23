"""Pydantic v2 schemas for Habit CRUD operations."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.enums import HabitPillar, TrackingType

FiniteNonNegFloat = Annotated[float, Field(ge=0, allow_inf_nan=False)]


def _strip_optional(value: object) -> object:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return value


def _strip_required_name(value: object) -> object:
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            raise ValueError("Habit name must not be blank or whitespace.")
        return stripped
    return value


class HabitCreate(BaseModel):
    """Payload for creating a new habit."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=120, description="Display name of the habit")
    description: str | None = Field(default=None, max_length=500)
    pillar: HabitPillar
    tracking_type: TrackingType
    target_value: FiniteNonNegFloat | None = Field(
        default=None,
        description="Optional non-negative numeric target (for counter habits).",
    )
    unit: str | None = Field(default=None, max_length=40)
    is_active: bool = Field(default=True)

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: object) -> object:
        return _strip_required_name(value)

    @field_validator("description", "unit", mode="before")
    @classmethod
    def strip_optional_text(cls, value: object) -> object:
        return _strip_optional(value)


class HabitUpdate(BaseModel):
    """Payload for partially updating an existing habit."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    pillar: HabitPillar | None = None
    tracking_type: TrackingType | None = None
    target_value: FiniteNonNegFloat | None = None
    unit: str | None = Field(default=None, max_length=40)
    is_active: bool | None = None

    @field_validator("name", mode="before")
    @classmethod
    def validate_name(cls, value: object) -> object:
        if value is None:
            return None
        return _strip_required_name(value)

    @field_validator("description", "unit", mode="before")
    @classmethod
    def strip_optional_text(cls, value: object) -> object:
        return _strip_optional(value)


class HabitRead(BaseModel):
    """Serialized representation of a habit."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str | None
    name: str
    description: str | None
    pillar: HabitPillar
    tracking_type: TrackingType
    target_value: float | None
    unit: str | None
    is_active: bool
    is_seeded: bool
    created_at: datetime
    updated_at: datetime
