"""Local calendar date and IANA timezone resolution helpers."""

from datetime import UTC, date, datetime, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.config import Settings, get_settings


def resolve_timezone(tz_name: str | None) -> tzinfo:
    """Resolve an explicit IANA timezone name or fall back to the host local timezone.

    Raises:
        ValueError: If ``tz_name`` is non-empty and not a valid IANA timezone identifier.
    """
    if tz_name is not None and tz_name.strip():
        candidate = tz_name.strip()
        try:
            return ZoneInfo(candidate)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Invalid IANA timezone identifier: '{candidate}'") from exc

    local_tz = datetime.now().astimezone().tzinfo
    return local_tz if local_tz is not None else UTC


def timezone_label(tz_name: str | None) -> str:
    """Return a stable display label for the resolved timezone."""
    tz = resolve_timezone(tz_name)
    if isinstance(tz, ZoneInfo):
        return tz.key
    label = tz.tzname(datetime.now(tz))
    return label if label else "local"


def today_local(
    settings: Settings | None = None,
    now_utc: datetime | None = None,
) -> date:
    """Return the current local calendar date (YYYY-MM-DD) in the configured timezone."""
    cfg = settings if settings is not None else get_settings()
    tz = resolve_timezone(cfg.TIMEZONE)
    instant = now_utc if now_utc is not None else datetime.now(UTC)
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=UTC)
    return instant.astimezone(tz).date()
