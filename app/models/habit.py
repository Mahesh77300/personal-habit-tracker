"""SQLAlchemy 2.0 ORM model for Habit."""

from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum,
    Float,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin
from app.models.enums import HabitPillar, TrackingType

if TYPE_CHECKING:
    from app.models.habit_log import HabitLog


class Habit(TimestampMixin, Base):
    """A tracked daily habit belonging to one of the five wellness pillars."""

    __tablename__ = "habits"
    __table_args__ = (
        CheckConstraint(
            "target_value IS NULL OR target_value >= 0",
            name="target_value_non_negative",
        ),
        Index("ix_habits_pillar_is_active", "pillar", "is_active"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str | None] = mapped_column(String(100), nullable=True, unique=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    pillar: Mapped[HabitPillar] = mapped_column(
        Enum(
            HabitPillar,
            native_enum=False,
            length=32,
            validate_strings=True,
            values_callable=lambda enum_cls: [m.value for m in enum_cls],
        ),
        nullable=False,
        index=True,
    )
    tracking_type: Mapped[TrackingType] = mapped_column(
        Enum(
            TrackingType,
            native_enum=False,
            length=32,
            validate_strings=True,
            values_callable=lambda enum_cls: [m.value for m in enum_cls],
        ),
        nullable=False,
    )
    target_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    is_seeded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    logs: Mapped[list["HabitLog"]] = relationship(
        back_populates="habit",
        cascade="all, delete-orphan",
    )


Index("ix_habits_pillar_lower_name", Habit.pillar, func.lower(Habit.name), unique=True)
