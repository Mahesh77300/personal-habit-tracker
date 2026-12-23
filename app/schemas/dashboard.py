"""Pydantic v2 schemas for the daily Dashboard summary endpoint."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.common import TimeStr
from app.schemas.daily_check_in import DailyCheckInRead
from app.schemas.habit import HabitRead
from app.schemas.habit_log import HabitLogRead

HabitDayStatus = Literal["completed", "partial", "unlogged"]


class HabitDashboardItem(BaseModel):
    """Status and analytics summary for a single active habit on the target date."""

    model_config = ConfigDict(from_attributes=True)

    habit: HabitRead
    log: HabitLogRead | None
    status: HabitDayStatus
    current_streak: int
    rolling_7d_completion_pct: float


class WakeTimePoint(BaseModel):
    """Single day entry in the wake-time trend window."""

    model_config = ConfigDict(from_attributes=True)

    log_date: date
    wake_time: TimeStr
    sleep_time: TimeStr


class WakeTimeTrend(BaseModel):
    """Chronological 7-day wake-time trend and circular average wake time."""

    model_config = ConfigDict(from_attributes=True)

    window_start: date
    window_end: date
    average_wake_time: TimeStr | None
    entries: list[WakeTimePoint]


class DashboardSummary(BaseModel):
    """Aggregated daily dashboard payload for a local calendar date."""

    model_config = ConfigDict(from_attributes=True)

    date: date
    timezone: str
    habits: list[HabitDashboardItem]
    daily_check_in: DailyCheckInRead | None
    current_streak: int
    rolling_7d_completion_pct: float
    wake_time_trend: WakeTimeTrend
