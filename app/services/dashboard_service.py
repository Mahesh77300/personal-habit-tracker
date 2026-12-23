"""Dashboard analytics, streaks, rolling 7-day rates, and circular wake-time averages."""

import math
from collections import defaultdict
from collections.abc import Sequence
from datetime import date, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import timezone_label, today_local
from app.core.config import Settings
from app.models.daily_check_in import DailyCheckIn
from app.models.habit import Habit
from app.models.habit_log import HabitLog
from app.schemas.daily_check_in import DailyCheckInRead
from app.schemas.dashboard import (
    DashboardSummary,
    HabitDashboardItem,
    HabitDayStatus,
    WakeTimePoint,
    WakeTimeTrend,
)
from app.schemas.habit import HabitRead
from app.schemas.habit_log import HabitLogRead

_SECONDS_PER_DAY = 86_400.0
_MINUTES_PER_DAY = 1_440
_ROLLING_WINDOW_DAYS = 7


def compute_habit_streak(completed_dates: set[date], target_date: date) -> int:
    """Count consecutive completed local days ending on target_date (or yesterday grace period)."""
    if target_date in completed_dates:
        cursor = target_date
    elif (target_date - timedelta(days=1)) in completed_dates:
        cursor = target_date - timedelta(days=1)
    else:
        return 0

    streak = 0
    while cursor in completed_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def compute_overall_streak(
    completed_dates_by_habit: Sequence[set[date]],
    target_date: date,
) -> int:
    """Count consecutive days on which every active habit was completed (grace period applied)."""
    if not completed_dates_by_habit:
        return 0

    common_completed = set.intersection(*completed_dates_by_habit)
    return compute_habit_streak(common_completed, target_date)


def compute_rolling_7d_pct(completed_days: int, expected_days: int) -> float:
    """Compute rolling 7-day completion percentage rounded to 1 decimal place."""
    if expected_days <= 0:
        return 0.0
    return round((completed_days / expected_days) * 100.0, 1)


def compute_circular_average_wake_time(wake_times: Sequence[time]) -> time | None:
    """Average clock times on the 24-hour unit circle using atan2(sum(sin), sum(cos)).

    Returns None when empty or when opposing times cancel out.
    """
    if not wake_times:
        return None

    sum_x = 0.0
    sum_y = 0.0
    for wt in wake_times:
        seconds = wt.hour * 3600 + wt.minute * 60 + wt.second
        angle = 2.0 * math.pi * (seconds / _SECONDS_PER_DAY)
        sum_x += math.cos(angle)
        sum_y += math.sin(angle)

    if math.hypot(sum_x, sum_y) < 1e-9:
        return None

    avg_angle = math.atan2(sum_y, sum_x) % (2.0 * math.pi)
    total_minutes = round((avg_angle / (2.0 * math.pi)) * _MINUTES_PER_DAY) % _MINUTES_PER_DAY
    hour, minute = divmod(total_minutes, 60)
    return time(hour=hour, minute=minute)


def _habit_day_status(log: HabitLog | None) -> HabitDayStatus:
    if log is None:
        return "unlogged"
    return "completed" if log.is_completed else "partial"


def get_dashboard_summary(
    db: Session,
    *,
    settings: Settings,
    target_date: date | None = None,
) -> DashboardSummary:
    """Build the dashboard summary using bounded batch queries (no N+1 per-habit lookups)."""
    resolved_date = target_date if target_date is not None else today_local(settings)
    window_start = resolved_date - timedelta(days=_ROLLING_WINDOW_DAYS - 1)

    active_habits = list(
        db.scalars(
            select(Habit)
            .where(Habit.is_active.is_(True))
            .order_by(Habit.pillar.asc(), Habit.id.asc())
        ).all()
    )
    active_ids = [habit.id for habit in active_habits]

    logs_by_habit_completed: dict[int, set[date]] = defaultdict(set)
    target_day_logs: dict[int, HabitLog] = {}

    if active_ids:
        all_logs = db.scalars(
            select(HabitLog).where(
                HabitLog.habit_id.in_(active_ids),
                HabitLog.log_date <= resolved_date,
            )
        ).all()
        for log in all_logs:
            if log.is_completed:
                logs_by_habit_completed[log.habit_id].add(log.log_date)
            if log.log_date == resolved_date:
                target_day_logs[log.habit_id] = log

    check_ins_window = list(
        db.scalars(
            select(DailyCheckIn)
            .where(
                DailyCheckIn.log_date >= window_start,
                DailyCheckIn.log_date <= resolved_date,
            )
            .order_by(DailyCheckIn.log_date.asc())
        ).all()
    )
    target_check_in = next(
        (ci for ci in check_ins_window if ci.log_date == resolved_date),
        None,
    )

    habit_items: list[HabitDashboardItem] = []
    completed_sets: list[set[date]] = []
    total_completed_in_window = 0

    for habit in active_habits:
        completed_dates = logs_by_habit_completed[habit.id]
        completed_sets.append(completed_dates)
        day_log = target_day_logs.get(habit.id)
        completed_in_window = sum(1 for d in completed_dates if window_start <= d <= resolved_date)
        total_completed_in_window += completed_in_window
        habit_items.append(
            HabitDashboardItem(
                habit=HabitRead.model_validate(habit),
                log=HabitLogRead.model_validate(day_log) if day_log is not None else None,
                status=_habit_day_status(day_log),
                current_streak=compute_habit_streak(completed_dates, resolved_date),
                rolling_7d_completion_pct=compute_rolling_7d_pct(
                    completed_in_window,
                    _ROLLING_WINDOW_DAYS,
                ),
            )
        )

    expected_total = len(active_habits) * _ROLLING_WINDOW_DAYS
    trend_entries = [
        WakeTimePoint(
            log_date=ci.log_date,
            wake_time=ci.wake_time,
            sleep_time=ci.sleep_time,
        )
        for ci in check_ins_window
    ]

    return DashboardSummary(
        date=resolved_date,
        timezone=timezone_label(settings.TIMEZONE),
        habits=habit_items,
        daily_check_in=(
            DailyCheckInRead.model_validate(target_check_in)
            if target_check_in is not None
            else None
        ),
        current_streak=compute_overall_streak(completed_sets, resolved_date),
        rolling_7d_completion_pct=compute_rolling_7d_pct(
            total_completed_in_window,
            expected_total,
        ),
        wake_time_trend=WakeTimeTrend(
            window_start=window_start,
            window_end=resolved_date,
            average_wake_time=compute_circular_average_wake_time(
                [ci.wake_time for ci in check_ins_window]
            ),
            entries=trend_entries,
        ),
    )
