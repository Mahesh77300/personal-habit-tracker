"""SQLAlchemy 2.0 ORM model for DailyCheckIn."""

from datetime import date, time

from sqlalchemy import CheckConstraint, Date, Integer, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class DailyCheckIn(TimestampMixin, Base):
    """Subjective daily wellness check-in keyed uniquely by local calendar log_date."""

    __tablename__ = "daily_check_ins"
    __table_args__ = (
        UniqueConstraint("log_date", name="uq_daily_check_ins_log_date"),
        CheckConstraint(
            "energy_score >= 1 AND energy_score <= 5",
            name="energy_score_range",
        ),
        CheckConstraint(
            "skin_score >= 1 AND skin_score <= 5",
            name="skin_score_range",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    log_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    wake_time: Mapped[time] = mapped_column(Time, nullable=False)
    sleep_time: Mapped[time] = mapped_column(Time, nullable=False)
    energy_score: Mapped[int] = mapped_column(Integer, nullable=False)
    skin_score: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
