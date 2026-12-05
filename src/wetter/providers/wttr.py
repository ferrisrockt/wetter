"""wttr.in (https://wttr.in) – ohne API-Key, 3 Tage im 3-Stunden-Raster."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from ..conditions import from_wwo
from ..i18n import t
from ..model import Current, Day, Forecast, Hour, Location
from ..util import clock_on, fnum, round_offset, utc_now
from .base import Provider

BASE = "https://wttr.in"


def _desc(block: dict, lang: str):
    for key in (f"lang_{lang}", "weatherDesc"):
        items = block.get(key)
        if isinstance(items, list) and items and isinstance(items[0], dict):
            value = str(items[0].get("value") or "").strip()
            if value:
                return value
    return None


def _offset(cur: dict) -> int | None:
    """Zeitzonen-Offset aus lokaler Beobachtungszeit und UTC-Beobachtungszeit."""
    local_text = cur.get("localObsDateTime")
    utc_text = cur.get("observation_time")
    if not local_text or not utc_text:
        return None
    try:
        local = datetime.strptime(str(local_text).strip()[:10], "%Y-%m-%d")
    except ValueError:
        return None
    local_clock = clock_on(local.date(), str(local_text).strip()[11:])
    if local_clock is None:
        return None
    now = utc_now()
    utc_clock = clock_on(now.date(), utc_text)
    if utc_clock is None:
        return None
    # passendes UTC-Datum wählen (gestern/heute/morgen)
    candidates = [utc_clock + timedelta(days=d) for d in (-1, 0, 1)]
    utc_obs = min(candidates, key=lambda c: abs((local_clock - c).total_seconds()))
    return round_offset((local_clock - utc_obs).total_seconds())


def parse(data: dict, loc: Location, lang: str) -> Forecast:
    cur_list = data.get("current_condition") or []
    cur = cur_list[0] if cur_list and isinstance(cur_list[0], dict) else {}
    offset = _offset(cur) if cur else None

    current = None
    if cur:
        obs = None
        text = str(cur.get("localObsDateTime") or "").strip()
        if len(text) >= 10:
            try:
                obs = clock_on(date.fromisoformat(text[:10]), text[11:])
            except ValueError:
                obs = None
        current = Current(
            time=obs,
            temperature=fnum(cur.get("temp_C")),
            feels_like=fnum(cur.get("FeelsLikeC")),
            humidity=fnum(cur.get("humidity")),
            precipitation=fnum(cur.get("precipMM")),
            wind_speed=fnum(cur.get("windspeedKmph")),
            wind_dir=fnum(cur.get("winddirDegree")),
            uv=fnum(cur.get("uvIndex")),
            condition=from_wwo(cur.get("weatherCode")),
            description=_desc(cur, lang),
        )

    hours: list[Hour] = []
    days: list[Day] = []
    for block in data.get("weather") or []:
        try:
            day = date.fromisoformat(str(block.get("date")))
        except ValueError:
            continue
        astro = (block.get("astronomy") or [{}])[0] or {}
        day_hours = []
        for item in block.get("hourly") or []:
            raw = str(item.get("time") or "0").strip().zfill(4)
            try:
                hh, mm = int(raw[:-2]), int(raw[-2:])
            except ValueError:
                continue
            rain = fnum(item.get("chanceofrain"))
            snow = fnum(item.get("chanceofsnow"))
            probs = [p for p in (rain, snow) if p is not None]
            h = Hour(
                time=datetime(day.year, day.month, day.day, hh % 24, mm % 60),
                temperature=fnum(item.get("tempC")),
                feels_like=fnum(item.get("FeelsLikeC")),
                humidity=fnum(item.get("humidity")),
                precipitation=fnum(item.get("precipMM")),
                precip_prob=max(probs) if probs else None,
                wind_speed=fnum(item.get("windspeedKmph")),
                wind_gust=fnum(item.get("WindGustKmph")),
                wind_dir=fnum(item.get("winddirDegree")),
                uv=fnum(item.get("uvIndex")),
                condition=from_wwo(item.get("weatherCode")),
                description=_desc(item, lang),
            )
            day_hours.append(h)
        hours.extend(day_hours)
        precip = [h.precipitation for h in day_hours if h.precipitation is not None]
        days.append(Day(
            date=day,
            temp_min=fnum(block.get("mintempC")),
            temp_max=fnum(block.get("maxtempC")),
            precipitation=sum(precip) if precip else None,
            wind_max=max((h.wind_speed for h in day_hours if h.wind_speed is not None), default=None),
            uv_max=fnum(block.get("uvIndex")),
            sunrise=clock_on(day, astro.get("sunrise")),
            sunset=clock_on(day, astro.get("sunset")),
        ))
    return Forecast(location=loc, provider="wttr.in", current=current, hours=hours, days=days,
                    utc_offset=offset)


class Wttr(Provider):
    name = "wttr"
    title = "wttr.in"
    homepage = "https://wttr.in"
    max_days = 3
    step = 3

    def forecast(self, loc: Location, days: int) -> Forecast:
        base = (self.settings.get("url") or BASE).rstrip("/")
        url = f"{base}/{loc.lat:.4f},{loc.lon:.4f}"
        data = self.get(url, {"format": "j1", "lang": self.lang})
        fc = parse(data, loc, self.lang)
        fc.notes.append(t("note.step", provider=self.title, n=3))
        return fc
