"""Ergänzt fehlende Werte einheitlich für alle Wetterdienste.

- Tageswerte aus Stundenwerten (falls der Dienst keine Tageswerte liefert)
- Luftfeuchte-Mittel, UV-Maximum, Regenwahrscheinlichkeit pro Tag
- gefühlte Temperatur (Windchill / Hitzeindex), falls nicht geliefert
- Sonnenauf- und -untergang (berechnet), falls nicht geliefert
- aktuelles Wetter aus dem passenden Stundenwert, falls nicht geliefert
"""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta

from .astro import sun_times
from .conditions import PRECIP, dominant
from .i18n import t
from .model import Current, Day, Forecast, Hour
from .util import round_offset, zone_offset


def apparent_temperature(temp, wind_kmh, humidity):
    """Gefühlte Temperatur in °C (Windchill unter 10 °C, Hitzeindex ab 27 °C)."""
    if temp is None:
        return None
    if temp <= 10.0 and wind_kmh is not None and wind_kmh > 4.8:
        v = wind_kmh ** 0.16
        return 13.12 + 0.6215 * temp - 11.37 * v + 0.3965 * temp * v
    if temp >= 27.0 and humidity is not None and humidity >= 40:
        f = temp * 9.0 / 5.0 + 32.0
        rh = humidity
        hi = (-42.379 + 2.04901523 * f + 10.14333127 * rh - 0.22475541 * f * rh
              - 0.00683783 * f * f - 0.05481717 * rh * rh + 0.00122874 * f * f * rh
              + 0.00085282 * f * rh * rh - 0.00000199 * f * f * rh * rh)
        return (hi - 32.0) * 5.0 / 9.0
    return temp


def _max(values):
    vals = [v for v in values if v is not None]
    return max(vals) if vals else None


def _min(values):
    vals = [v for v in values if v is not None]
    return min(vals) if vals else None


def _mean(values):
    vals = [v for v in values if v is not None]
    return sum(vals) / len(vals) if vals else None


def _daytime(hours: list[Hour]) -> list[Hour]:
    day = [h for h in hours if 7 <= h.time.hour <= 20]
    return day or hours


def group_by_date(hours: list[Hour]) -> dict:
    groups: dict = defaultdict(list)
    for h in hours:
        groups[h.time.date()].append(h)
    return groups


def days_from_hours(hours: list[Hour]) -> list[Day]:
    groups = group_by_date(hours)
    dates = sorted(groups)
    days: list[Day] = []
    for i, d in enumerate(dates):
        hs = groups[d]
        if i == len(dates) - 1 and len(dates) > 1 and len(hs) < 3:
            continue  # angeschnittener letzter Tag mit zu wenigen Werten
        precip = [h.precipitation for h in hs if h.precipitation is not None]
        windiest = max((h for h in hs if h.wind_speed is not None),
                       key=lambda h: h.wind_speed, default=None)
        days.append(Day(
            date=d,
            temp_min=_min(h.temperature for h in hs),
            temp_max=_max(h.temperature for h in hs),
            precipitation=sum(precip) if precip else None,
            precip_prob=_max(h.precip_prob for h in hs),
            wind_max=windiest.wind_speed if windiest else None,
            wind_gust_max=_max(h.wind_gust for h in hs),
            wind_dir=windiest.wind_dir if windiest else None,
            humidity=_mean(h.humidity for h in hs),
            uv_max=_max(h.uv for h in hs),
            condition=dominant([h.condition for h in _daytime(hs)]),
        ))
    return days


def detect_step(hours: list[Hour]) -> int:
    diffs = []
    for a, b in zip(hours, hours[1:]):
        secs = (b.time - a.time).total_seconds()
        if secs > 0:
            diffs.append(int(round(secs / 3600.0)))
    return max(1, min(diffs)) if diffs else 1


def hour_at(hours: list[Hour], when, step: int) -> Hour | None:
    """Stundenwert, dessen Zeitraum `when` enthält."""
    best = None
    for h in hours:
        if h.time <= when < h.time + timedelta(hours=step):
            return h
        if h.time <= when:
            best = h
    return best


def enrich(fc: Forecast) -> Forecast:
    fc.hours.sort(key=lambda h: h.time)
    fc.hourly_step = detect_step(fc.hours)
    loc = fc.location
    if fc.utc_offset is None:
        fc.utc_offset = zone_offset(loc.timezone)

    feels_computed = False
    for h in fc.hours:
        if h.feels_like is None and h.temperature is not None:
            h.feels_like = apparent_temperature(h.temperature, h.wind_speed, h.humidity)
            feels_computed = True

    if not fc.days and fc.hours:
        fc.days = days_from_hours(fc.hours)

    groups = group_by_date(fc.hours)
    offset = fc.utc_offset if fc.utc_offset is not None else round_offset(loc.lon / 15.0 * 3600)
    sun_computed = False
    for d in fc.days:
        hs = groups.get(d.date, [])
        if hs:
            if d.humidity is None:
                d.humidity = _mean(h.humidity for h in hs)
            if d.uv_max is None:
                d.uv_max = _max(h.uv for h in hs)
            if d.precip_prob is None:
                d.precip_prob = _max(h.precip_prob for h in hs)
            if d.wind_gust_max is None:
                d.wind_gust_max = _max(h.wind_gust for h in hs)
            if d.condition is None:
                d.condition = dominant([h.condition for h in _daytime(hs)])
            elif (d.condition in PRECIP and d.precipitation is not None
                  and d.precipitation < 0.1):
                # Tagescode meldet Niederschlag (z. B. kurzer Niesel nachts), Menge aber 0 mm:
                # dann den vorherrschenden trockenen Zustand der Tagesstunden zeigen
                dry = [h.condition for h in _daytime(hs) if h.condition and h.condition not in PRECIP]
                if dry:
                    d.condition = dominant(dry)
        if d.sunrise is None and d.sunset is None and d.sun_note is None:
            d.sunrise, d.sunset, d.sun_note = sun_times(d.date, loc.lat, loc.lon, offset)
            sun_computed = True

    now = fc.now()
    if fc.current is None and fc.hours:
        h = hour_at(fc.hours, now, fc.hourly_step)
        if h is not None:
            fc.current = Current(
                time=h.time, temperature=h.temperature, feels_like=h.feels_like,
                humidity=h.humidity, precipitation=h.precipitation,
                wind_speed=h.wind_speed, wind_gust=h.wind_gust, wind_dir=h.wind_dir,
                uv=h.uv, condition=h.condition, description=h.description, is_day=h.is_day,
            )
    cur = fc.current
    if cur is not None:
        ref = hour_at(fc.hours, now, fc.hourly_step) if fc.hours else None
        if ref is not None:
            if cur.uv is None:
                cur.uv = ref.uv
            if cur.wind_gust is None:
                cur.wind_gust = ref.wind_gust
            if cur.condition is None:
                cur.condition = ref.condition
            if cur.is_day is None:
                cur.is_day = ref.is_day
        if cur.feels_like is None and cur.temperature is not None:
            cur.feels_like = apparent_temperature(cur.temperature, cur.wind_speed, cur.humidity)
            feels_computed = True
        if cur.is_day is None:
            today = next((d for d in fc.days if d.date == now.date()), None)
            if today and today.sunrise and today.sunset:
                cur.is_day = today.sunrise <= now <= today.sunset

    for h in fc.hours:
        if h.is_day is None:
            day = next((d for d in fc.days if d.date == h.time.date()), None)
            if day and day.sunrise and day.sunset:
                mid = h.time + timedelta(minutes=30)
                h.is_day = day.sunrise <= mid <= day.sunset

    if sun_computed:
        fc.notes.append(t("note.sun_computed"))
    if feels_computed:
        fc.notes.append(t("note.feels_computed"))
    return fc
