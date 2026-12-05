"""Open-Meteo (https://open-meteo.com) – weltweit, kostenlos, ohne API-Key."""

from __future__ import annotations

from datetime import date

from ..conditions import from_wmo
from ..model import Current, Day, Forecast, Hour, Location
from ..util import fnum, parse_iso
from .base import Provider, series

CURRENT_VARS = ("temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,"
                "weather_code,wind_speed_10m,wind_direction_10m,wind_gusts_10m,is_day")
HOURLY_VARS = ("temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,"
               "precipitation_probability,weather_code,wind_speed_10m,wind_direction_10m,"
               "wind_gusts_10m,uv_index,is_day")
DAILY_VARS = ("weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,"
              "precipitation_probability_max,wind_speed_10m_max,wind_gusts_10m_max,"
              "wind_direction_10m_dominant,sunrise,sunset,uv_index_max")


def _bool(value):
    if value is None:
        return None
    return bool(value)


def parse(data: dict, loc: Location, provider_title: str = "Open-Meteo") -> Forecast:
    offset = data.get("utc_offset_seconds")
    offset = int(offset) if isinstance(offset, (int, float)) else None
    if not loc.timezone and isinstance(data.get("timezone"), str) and data["timezone"] != "GMT":
        loc.timezone = data["timezone"]

    cur = data.get("current") or {}
    current = None
    if cur:
        current = Current(
            time=parse_iso(cur.get("time")),
            temperature=fnum(cur.get("temperature_2m")),
            feels_like=fnum(cur.get("apparent_temperature")),
            humidity=fnum(cur.get("relative_humidity_2m")),
            precipitation=fnum(cur.get("precipitation")),
            wind_speed=fnum(cur.get("wind_speed_10m")),
            wind_gust=fnum(cur.get("wind_gusts_10m")),
            wind_dir=fnum(cur.get("wind_direction_10m")),
            condition=from_wmo(cur.get("weather_code")),
            is_day=_bool(cur.get("is_day")),
        )

    hourly = data.get("hourly") or {}
    times = hourly.get("time") or []
    n = len(times)
    cols = {name: series(hourly, name, n) for name in HOURLY_VARS.split(",")}
    hours = []
    for i, stamp in enumerate(times):
        when = parse_iso(stamp)
        if when is None:
            continue
        hours.append(Hour(
            time=when,
            temperature=fnum(cols["temperature_2m"][i]),
            feels_like=fnum(cols["apparent_temperature"][i]),
            humidity=fnum(cols["relative_humidity_2m"][i]),
            precipitation=fnum(cols["precipitation"][i]),
            precip_prob=fnum(cols["precipitation_probability"][i]),
            wind_speed=fnum(cols["wind_speed_10m"][i]),
            wind_gust=fnum(cols["wind_gusts_10m"][i]),
            wind_dir=fnum(cols["wind_direction_10m"][i]),
            uv=fnum(cols["uv_index"][i]),
            condition=from_wmo(cols["weather_code"][i]),
            is_day=_bool(cols["is_day"][i]),
        ))

    daily = data.get("daily") or {}
    dtimes = daily.get("time") or []
    m = len(dtimes)
    dcols = {name: series(daily, name, m) for name in DAILY_VARS.split(",")}
    days = []
    for i, stamp in enumerate(dtimes):
        try:
            day = date.fromisoformat(str(stamp))
        except ValueError:
            continue
        days.append(Day(
            date=day,
            temp_min=fnum(dcols["temperature_2m_min"][i]),
            temp_max=fnum(dcols["temperature_2m_max"][i]),
            precipitation=fnum(dcols["precipitation_sum"][i]),
            precip_prob=fnum(dcols["precipitation_probability_max"][i]),
            wind_max=fnum(dcols["wind_speed_10m_max"][i]),
            wind_gust_max=fnum(dcols["wind_gusts_10m_max"][i]),
            wind_dir=fnum(dcols["wind_direction_10m_dominant"][i]),
            uv_max=fnum(dcols["uv_index_max"][i]),
            sunrise=parse_iso(dcols["sunrise"][i]),
            sunset=parse_iso(dcols["sunset"][i]),
            condition=from_wmo(dcols["weather_code"][i]),
        ))
        # Fehlen Sonnenzeiten (Polarnacht/Mitternachtssonne), berechnet enrich() sie.

    return Forecast(location=loc, provider=provider_title, current=current, hours=hours,
                    days=days, utc_offset=offset)


class OpenMeteo(Provider):
    name = "open-meteo"
    title = "Open-Meteo"
    homepage = "https://open-meteo.com"
    max_days = 16
    URL = "https://api.open-meteo.com/v1/forecast"
    CUSTOMER_URL = "https://customer-api.open-meteo.com/v1/forecast"
    key_env = ("WETTER_OPENMETEO_KEY",)

    def forecast(self, loc: Location, days: int) -> Forecast:
        params = {
            "latitude": f"{loc.lat:.4f}",
            "longitude": f"{loc.lon:.4f}",
            "current": CURRENT_VARS,
            "hourly": HOURLY_VARS,
            "daily": DAILY_VARS,
            "timezone": "auto",
            "forecast_days": max(1, min(days, self.max_days)),
            "wind_speed_unit": "kmh",
            "temperature_unit": "celsius",
            "precipitation_unit": "mm",
        }
        model = str(self.settings.get("model") or "").strip()
        if model and model != "best_match":
            params["models"] = model
        key = self.api_key(required=False)
        url = self.settings.get("url") or (self.CUSTOMER_URL if key else self.URL)
        if key:
            params["apikey"] = key
        data = self.get(url, params, secrets=(key,))
        return parse(data, loc, self.title)
