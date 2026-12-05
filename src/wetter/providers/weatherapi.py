"""WeatherAPI.com (https://www.weatherapi.com) – API-Key nötig (kostenlos: 3 Tage).

Liefert stündliche Werte, UV-Index, Sonnenzeiten und weltweit Wetterwarnungen.
"""

from __future__ import annotations

from datetime import date, datetime

from ..conditions import from_weatherapi
from ..model import Alert, Current, Day, Forecast, Hour, Location
from ..util import clock_on, fnum, from_unix, naive_local, parse_iso, round_offset
from .base import Provider, normalize_severity

BASE = "https://api.weatherapi.com/v1"


def _local(text):
    try:
        return datetime.strptime(str(text).strip(), "%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        return None


def _cond(block: dict):
    cond = block.get("condition") or {}
    return from_weatherapi(cond.get("code")), cond.get("text")


def _bool(value):
    return None if value is None else bool(value)


def parse(data: dict, loc: Location) -> Forecast:
    location = data.get("location") or {}
    offset = None
    local_now = _local(location.get("localtime"))
    utc_now = from_unix(location.get("localtime_epoch"), 0)
    if local_now and utc_now:
        offset = round_offset((local_now - utc_now).total_seconds())
    if not loc.timezone and location.get("tz_id"):
        loc.timezone = location["tz_id"]

    cur = data.get("current") or {}
    current = None
    if cur:
        cond, desc = _cond(cur)
        current = Current(
            time=_local(cur.get("last_updated")),
            temperature=fnum(cur.get("temp_c")),
            feels_like=fnum(cur.get("feelslike_c")),
            humidity=fnum(cur.get("humidity")),
            precipitation=fnum(cur.get("precip_mm")),
            wind_speed=fnum(cur.get("wind_kph")),
            wind_gust=fnum(cur.get("gust_kph")),
            wind_dir=fnum(cur.get("wind_degree")),
            uv=fnum(cur.get("uv")),
            condition=cond, description=desc, is_day=_bool(cur.get("is_day")),
        )

    hours, days = [], []
    for fday in (data.get("forecast") or {}).get("forecastday") or []:
        try:
            day = date.fromisoformat(str(fday.get("date")))
        except ValueError:
            continue
        for item in fday.get("hour") or []:
            when = _local(item.get("time"))
            if when is None:
                continue
            cond, desc = _cond(item)
            probs = [p for p in (fnum(item.get("chance_of_rain")), fnum(item.get("chance_of_snow")))
                     if p is not None]
            hours.append(Hour(
                time=when,
                temperature=fnum(item.get("temp_c")),
                feels_like=fnum(item.get("feelslike_c")),
                humidity=fnum(item.get("humidity")),
                precipitation=fnum(item.get("precip_mm")),
                precip_prob=max(probs) if probs else None,
                wind_speed=fnum(item.get("wind_kph")),
                wind_gust=fnum(item.get("gust_kph")),
                wind_dir=fnum(item.get("wind_degree")),
                uv=fnum(item.get("uv")),
                condition=cond, description=desc, is_day=_bool(item.get("is_day")),
            ))
        d = fday.get("day") or {}
        astro = fday.get("astro") or {}
        cond, desc = _cond(d)
        probs = [p for p in (fnum(d.get("daily_chance_of_rain")), fnum(d.get("daily_chance_of_snow")))
                 if p is not None]
        days.append(Day(
            date=day,
            temp_min=fnum(d.get("mintemp_c")),
            temp_max=fnum(d.get("maxtemp_c")),
            precipitation=fnum(d.get("totalprecip_mm")),
            precip_prob=max(probs) if probs else None,
            wind_max=fnum(d.get("maxwind_kph")),
            humidity=fnum(d.get("avghumidity")),
            uv_max=fnum(d.get("uv")),
            sunrise=clock_on(day, astro.get("sunrise")),
            sunset=clock_on(day, astro.get("sunset")),
            condition=cond, description=desc,
        ))

    alerts = []
    for item in (data.get("alerts") or {}).get("alert") or []:
        alerts.append(Alert(
            title=str(item.get("headline") or item.get("event") or "?"),
            severity=normalize_severity(item.get("severity")),
            start=naive_local(parse_iso(item.get("effective")), offset),
            end=naive_local(parse_iso(item.get("expires")), offset),
            description=item.get("desc"),
            instruction=item.get("instruction"),
            sender=item.get("areas") or None,
        ))

    return Forecast(location=loc, provider="WeatherAPI.com", current=current, hours=hours,
                    days=days, alerts=alerts, alerts_source="WeatherAPI.com", utc_offset=offset)


class WeatherAPI(Provider):
    name = "weatherapi"
    title = "WeatherAPI.com"
    homepage = "https://www.weatherapi.com"
    max_days = 3  # kostenloser Tarif; mit bezahltem Tarif über max_days erhöhbar
    alerts_mode = "yes"
    needs_key = True
    key_env = ("WETTER_WEATHERAPI_KEY",)

    def __init__(self, settings=None, lang="de", timeout=15):
        super().__init__(settings, lang, timeout)
        try:
            self.max_days = int(self.settings.get("max_days", self.max_days))
        except (TypeError, ValueError):
            pass

    def forecast(self, loc: Location, days: int) -> Forecast:
        key = self.api_key()
        base = (self.settings.get("url") or BASE).rstrip("/")
        params = {"key": key, "q": f"{loc.lat:.4f},{loc.lon:.4f}",
                  "days": max(1, min(days, self.max_days)), "aqi": "no", "alerts": "yes",
                  "lang": self.lang}
        data = self.get(f"{base}/forecast.json", params, secrets=(key,))
        return parse(data, loc)

    def alerts(self, loc: Location, utc_offset: int | None = None):
        return self.forecast(loc, 1).alerts
