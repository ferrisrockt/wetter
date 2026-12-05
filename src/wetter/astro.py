"""Sonnenauf- und -untergang (Almanac-Algorithmus, Genauigkeit ca. 1–2 Minuten).

Wird genutzt, wenn ein Wetterdienst keine Sonnenzeiten liefert (z. B. Bright Sky).
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta

ZENITH = 90.833  # offizieller Sonnenauf-/untergang inkl. Refraktion


def _sin(deg: float) -> float:
    return math.sin(math.radians(deg))


def _cos(deg: float) -> float:
    return math.cos(math.radians(deg))


def _tan(deg: float) -> float:
    return math.tan(math.radians(deg))


def _event_utc(day: date, lat: float, lon: float, rising: bool):
    """Uhrzeit (Stunden, UTC) des Ereignisses oder 'polar_night' / 'midnight_sun'."""
    lat = max(-89.9, min(89.9, lat))
    n = day.timetuple().tm_yday
    lng_hour = lon / 15.0
    t = n + ((6.0 if rising else 18.0) - lng_hour) / 24.0
    m = 0.9856 * t - 3.289
    l = (m + 1.916 * _sin(m) + 0.020 * _sin(2 * m) + 282.634) % 360.0
    ra = math.degrees(math.atan(0.91764 * _tan(l))) % 360.0
    ra += (math.floor(l / 90.0) * 90.0) - (math.floor(ra / 90.0) * 90.0)
    ra /= 15.0
    sin_dec = 0.39782 * _sin(l)
    cos_dec = math.cos(math.asin(sin_dec))
    cos_h = (_cos(ZENITH) - sin_dec * _sin(lat)) / (cos_dec * _cos(lat))
    if cos_h > 1:
        return "polar_night"
    if cos_h < -1:
        return "midnight_sun"
    h = math.degrees(math.acos(cos_h))
    if rising:
        h = 360.0 - h
    h /= 15.0
    local_mean = h + ra - 0.06571 * t - 6.622
    return (local_mean - lng_hour) % 24.0


def sun_times(day: date, lat: float, lon: float, utc_offset: int):
    """(sunrise, sunset, note) als lokale Zeiten ohne tzinfo.

    note ist None oder 'polar_night' / 'midnight_sun' (dann sind beide Zeiten None).
    """
    rise = _event_utc(day, lat, lon, True)
    sset = _event_utc(day, lat, lon, False)
    if isinstance(rise, str) or isinstance(sset, str):
        note = rise if isinstance(rise, str) else sset
        return None, None, note
    base = datetime(day.year, day.month, day.day)
    off_h = utc_offset / 3600.0

    def to_local(ut: float) -> datetime:
        local = (ut + off_h) % 24.0
        return (base + timedelta(hours=local)).replace(second=0, microsecond=0)

    return to_local(rise), to_local(sset), None
