"""Unit tests for streak, rolling 7-day completion, and circular wake-time helpers."""

from datetime import date, time

from app.services.dashboard_service import (
    compute_circular_average_wake_time,
    compute_habit_streak,
    compute_overall_streak,
    compute_rolling_7d_pct,
)


def test_habit_streak_consecutive_including_today() -> None:
    target = date(2026, 12, 23)
    dates = {date(2026, 12, 20), date(2026, 12, 21), date(2026, 12, 22), date(2026, 12, 23)}
    assert compute_habit_streak(dates, target) == 4


def test_habit_streak_today_unlogged_grace_period() -> None:
    target = date(2026, 12, 23)
    dates = {date(2026, 12, 20), date(2026, 12, 21), date(2026, 12, 22)}
    assert compute_habit_streak(dates, target) == 3


def test_habit_streak_resets_when_yesterday_missed() -> None:
    target = date(2026, 12, 23)
    dates = {date(2026, 12, 19), date(2026, 12, 20), date(2026, 12, 21)}
    assert compute_habit_streak(dates, target) == 0


def test_habit_streak_handles_year_rollover() -> None:
    target = date(2027, 1, 3)
    dates = {
        date(2026, 12, 30),
        date(2026, 12, 31),
        date(2027, 1, 1),
        date(2027, 1, 2),
        date(2027, 1, 3),
    }
    assert compute_habit_streak(dates, target) == 5


def test_habit_streak_handles_leap_day() -> None:
    target = date(2028, 3, 2)
    dates = {date(2028, 2, 28), date(2028, 2, 29), date(2028, 3, 1), date(2028, 3, 2)}
    assert compute_habit_streak(dates, target) == 4


def test_overall_streak_zero_when_no_active_habits() -> None:
    assert compute_overall_streak([], date(2026, 12, 23)) == 0


def test_overall_streak_requires_all_active_habits_completed() -> None:
    target = date(2026, 12, 23)
    h1 = {date(2026, 12, 21), date(2026, 12, 22), date(2026, 12, 23)}
    h2 = {date(2026, 12, 21), date(2026, 12, 22)}  # today unlogged
    assert compute_overall_streak([h1, h2], target) == 2

    h3 = {date(2026, 12, 22)}  # missed 21st
    assert compute_overall_streak([h1, h2, h3], target) == 1


def test_rolling_7d_pct_rounding_and_zero_division_guard() -> None:
    assert compute_rolling_7d_pct(0, 0) == 0.0
    assert compute_rolling_7d_pct(0, 7) == 0.0
    assert compute_rolling_7d_pct(6, 7) == 85.7
    assert compute_rolling_7d_pct(5, 7) == 71.4
    assert compute_rolling_7d_pct(14, 14) == 100.0


def test_circular_average_wake_time_normal_cluster() -> None:
    avg = compute_circular_average_wake_time([time(7, 0), time(7, 10), time(7, 20)])
    assert avg == time(7, 10)


def test_circular_average_wake_time_midnight_boundary() -> None:
    avg = compute_circular_average_wake_time([time(23, 55), time(0, 5)])
    assert avg == time(0, 0)

    avg_late = compute_circular_average_wake_time([time(23, 50), time(0, 0)])
    assert avg_late == time(23, 55)


def test_circular_average_wake_time_empty_and_canceling_opposites() -> None:
    assert compute_circular_average_wake_time([]) is None
    assert compute_circular_average_wake_time([time(0, 0), time(12, 0)]) is None
