"""Unit tests for local calendar date and IANA timezone resolution."""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest

from app.core.clock import resolve_timezone, timezone_label, today_local
from app.core.config import Settings


def test_resolve_explicit_iana_timezone() -> None:
    tz = resolve_timezone("America/New_York")
    assert isinstance(tz, ZoneInfo)
    assert tz.key == "America/New_York"
    assert timezone_label("America/New_York") == "America/New_York"


def test_resolve_system_fallback_when_unset() -> None:
    tz = resolve_timezone(None)
    assert tz is not None
    assert resolve_timezone("   ") is not None
    assert timezone_label(None) != ""


def test_resolve_invalid_timezone_raises_value_error() -> None:
    with pytest.raises(ValueError, match="Invalid IANA timezone identifier"):
        resolve_timezone("Mars/Olympus_Mons")


def test_today_local_respects_utc_midnight_boundary_behind_utc() -> None:
    # 2027-01-01 02:30 UTC is still 2026-12-31 21:30 EST in America/New_York.
    settings = Settings(TIMEZONE="America/New_York", SEED_ON_STARTUP=False)
    instant = datetime(2027, 1, 1, 2, 30, tzinfo=UTC)
    assert today_local(settings=settings, now_utc=instant) == date(2026, 12, 31)


def test_today_local_respects_utc_midnight_boundary_ahead_of_utc() -> None:
    # 2026-12-31 20:00 UTC is already 2027-01-01 05:00 JST in Asia/Tokyo.
    settings = Settings(TIMEZONE="Asia/Tokyo", SEED_ON_STARTUP=False)
    instant = datetime(2026, 12, 31, 20, 0, tzinfo=UTC)
    assert today_local(settings=settings, now_utc=instant) == date(2027, 1, 1)


def test_today_local_treats_naive_now_utc_as_utc() -> None:
    settings = Settings(TIMEZONE="America/Los_Angeles", SEED_ON_STARTUP=False)
    naive = datetime(2028, 3, 1, 3, 0)  # 2028-02-29 19:00 PST (leap day!)
    assert today_local(settings=settings, now_utc=naive) == date(2028, 2, 29)
