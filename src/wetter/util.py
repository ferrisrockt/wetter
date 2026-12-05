"""Small helpers for numbers and times."""

from __future__ import annotations

import math
import re
from datetime import date, datetime, timedelta, timezone


def fnum(value) -> float | None:
    """Convert numbers or numeric strings to float, otherwise None."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value) if math.isfinite(value) else None
    try:
        x = float(str(value).strip().replace(",", "."))
    except ValueError:
        return None
    return x if math.isfinite(x) else None


def parse_iso(text) -> datetime | None:
    if not text:
        return None
    try:
        return datetime.fromisoformat(str(text).strip().replace("Z", "+00:00"))
    except ValueError:
        return None


def naive_local(dt: datetime | None, utc_offset: int | None) -> datetime | None:
    """Timezone-aware time -> local time of the location without tzinfo."""
    if dt is None or dt.tzinfo is None:
        return dt
    if utc_offset is None:
        return dt.replace(tzinfo=None)
    return (dt.astimezone(timezone.utc) + timedelta(seconds=utc_offset)).replace(tzinfo=None)


def from_unix(ts, utc_offset: int | None) -> datetime | None:
    value = fnum(ts)
    if value is None:
        return None
    return datetime(1970, 1, 1) + timedelta(seconds=value + (utc_offset or 0))


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def zone_offset(tzname: str | None) -> int | None:
    if not tzname:
        return None
    try:
        from zoneinfo import ZoneInfo

        off = datetime.now(ZoneInfo(tzname)).utcoffset()
    except Exception:  # zoneinfo missing (e.g. Windows without tzdata) or unknown zone
        return None
    return int(off.total_seconds()) if off is not None else None


def location_now(utc_offset: int | None, tzname: str | None = None) -> datetime:
    if utc_offset is None:
        utc_offset = zone_offset(tzname)
    if utc_offset is not None:
        return utc_now() + timedelta(seconds=utc_offset)
    return datetime.now()


def round_offset(seconds: float) -> int:
    """Round a time difference to 15 minutes (timezone offset)."""
    return int(round(seconds / 900.0)) * 900


_CLOCK_RE = re.compile(r"^(\d{1,2}):(\d{2})\s*([AaPp][Mm])?$")


def clock_on(day: date, text) -> datetime | None:
    """'08:03 AM' or '20:15' on `day`; None for 'No sunrise' and similar."""
    if not text:
        return None
    m = _CLOCK_RE.match(str(text).strip())
    if not m:
        return None
    hour, minute = int(m.group(1)), int(m.group(2))
    ampm = (m.group(3) or "").upper()
    if ampm:
        if hour == 12:
            hour = 0
        if ampm == "PM":
            hour += 12
    if hour > 23 or minute > 59:
        return None
    return datetime(day.year, day.month, day.day, hour, minute)
