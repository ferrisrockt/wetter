"""OpenWeatherMap (https://openweathermap.org) – API-Key nötig.

Standard (kostenloser Key): aktuelles Wetter + 5-Tage-Vorhersage im 3-Stunden-Raster.
onecall = true: One Call API 3.0 mit stündlichen Werten (48 h), 8 Tagen, UV-Index
und Wetterwarnungen (eigenes Abo bei OpenWeatherMap nötig).
"""

from __future__ import annotations

from ..conditions import from_owm
from ..enrich import days_from_hours
from ..i18n import t
from ..model import Alert, Current, Day, Forecast, Hour, Location
from ..util import fnum, from_unix
from .base import Provider

BASE = "https://api.openweathermap.org/data"


def _ms_to_kmh(value):
    v = fnum(value)
    return v * 3.6 if v is not None else None


def _precip(block, key: str):
    """rain/snow: {'1h': x} bzw. {'3h': x} oder (One Call daily) direkt eine Zahl."""
    total = None
    for kind in ("rain", "snow"):
        value = block.get(kind)
        if isinstance(value, dict):
            value = value.get(key)
        value = fnum(value)
        if value is not None:
            total = (total or 0.0) + value
    return total


def _weather(block):
    items = block.get("weather") or []
    first = items[0] if items and isinstance(items[0], dict) else {}
    icon = str(first.get("icon") or "")
    is_day = True if icon.endswith("d") else False if icon.endswith("n") else None
    return from_owm(first.get("id")), first.get("description"), is_day


def _pop(value):
    v = fnum(value)
    return v * 100.0 if v is not None else None


def parse_free(cur: dict, fc_data: dict, loc: Location) -> Forecast:
    city = fc_data.get("city") or {}
    offset = cur.get("timezone") if cur.get("timezone") is not None else city.get("timezone")
    offset = int(offset) if isinstance(offset, (int, float)) else None

    main = cur.get("main") or {}
    wind = cur.get("wind") or {}
    cond, desc, is_day = _weather(cur)
    current = Current(
        time=from_unix(cur.get("dt"), offset),
        temperature=fnum(main.get("temp")),
        feels_like=fnum(main.get("feels_like")),
        humidity=fnum(main.get("humidity")),
        precipitation=_precip(cur, "1h") or 0.0,
        wind_speed=_ms_to_kmh(wind.get("speed")),
        wind_gust=_ms_to_kmh(wind.get("gust")),
        wind_dir=fnum(wind.get("deg")),
        condition=cond, description=desc, is_day=is_day,
    ) if cur else None

    hours = []
    for item in fc_data.get("list") or []:
        when = from_unix(item.get("dt"), offset)
        if when is None:
            continue
        m = item.get("main") or {}
        w = item.get("wind") or {}
        cond, desc, is_day = _weather(item)
        hours.append(Hour(
            time=when,
            temperature=fnum(m.get("temp")),
            feels_like=fnum(m.get("feels_like")),
            humidity=fnum(m.get("humidity")),
            precipitation=_precip(item, "3h") or 0.0,
            precip_prob=_pop(item.get("pop")),
            wind_speed=_ms_to_kmh(w.get("speed")),
            wind_gust=_ms_to_kmh(w.get("gust")),
            wind_dir=fnum(w.get("deg")),
            condition=cond, description=desc, is_day=is_day,
        ))

    hours.sort(key=lambda h: h.time)
    days = days_from_hours(hours)
    # Sonnenzeiten für heute aus den aktuellen Daten (übrige Tage berechnet enrich())
    sys_ = cur.get("sys") or {}
    sunrise = from_unix(sys_.get("sunrise") or city.get("sunrise"), offset)
    sunset = from_unix(sys_.get("sunset") or city.get("sunset"), offset)
    if sunrise and sunset:
        for d in days:
            if d.date == sunrise.date():
                d.sunrise, d.sunset = sunrise, sunset
    return Forecast(location=loc, provider="OpenWeatherMap", current=current, hours=hours,
                    days=days, utc_offset=offset)


def parse_onecall(data: dict, loc: Location, lang: str) -> Forecast:
    offset = data.get("timezone_offset")
    offset = int(offset) if isinstance(offset, (int, float)) else None
    if not loc.timezone and isinstance(data.get("timezone"), str):
        loc.timezone = data["timezone"]

    cur = data.get("current") or {}
    current = None
    if cur:
        cond, desc, is_day = _weather(cur)
        current = Current(
            time=from_unix(cur.get("dt"), offset),
            temperature=fnum(cur.get("temp")),
            feels_like=fnum(cur.get("feels_like")),
            humidity=fnum(cur.get("humidity")),
            precipitation=_precip(cur, "1h") or 0.0,
            wind_speed=_ms_to_kmh(cur.get("wind_speed")),
            wind_gust=_ms_to_kmh(cur.get("wind_gust")),
            wind_dir=fnum(cur.get("wind_deg")),
            uv=fnum(cur.get("uvi")),
            condition=cond, description=desc, is_day=is_day,
        )

    hours = []
    for item in data.get("hourly") or []:
        when = from_unix(item.get("dt"), offset)
        if when is None:
            continue
        cond, desc, is_day = _weather(item)
        hours.append(Hour(
            time=when,
            temperature=fnum(item.get("temp")),
            feels_like=fnum(item.get("feels_like")),
            humidity=fnum(item.get("humidity")),
            precipitation=_precip(item, "1h") or 0.0,
            precip_prob=_pop(item.get("pop")),
            wind_speed=_ms_to_kmh(item.get("wind_speed")),
            wind_gust=_ms_to_kmh(item.get("wind_gust")),
            wind_dir=fnum(item.get("wind_deg")),
            uv=fnum(item.get("uvi")),
            condition=cond, description=desc, is_day=is_day,
        ))

    days = []
    for item in data.get("daily") or []:
        when = from_unix(item.get("dt"), offset)
        if when is None:
            continue
        temp = item.get("temp") or {}
        cond, desc, _ = _weather(item)
        days.append(Day(
            date=when.date(),
            temp_min=fnum(temp.get("min")),
            temp_max=fnum(temp.get("max")),
            precipitation=_precip(item, "") or 0.0,
            precip_prob=_pop(item.get("pop")),
            wind_max=_ms_to_kmh(item.get("wind_speed")),
            wind_gust_max=_ms_to_kmh(item.get("wind_gust")),
            wind_dir=fnum(item.get("wind_deg")),
            humidity=fnum(item.get("humidity")),
            uv_max=fnum(item.get("uvi")),
            sunrise=from_unix(item.get("sunrise"), offset) if item.get("sunrise") else None,
            sunset=from_unix(item.get("sunset"), offset) if item.get("sunset") else None,
            condition=cond, description=desc,
        ))

    alerts = []
    for item in data.get("alerts") or []:
        alerts.append(Alert(
            title=str(item.get("event") or "?"),
            start=from_unix(item.get("start"), offset),
            end=from_unix(item.get("end"), offset),
            description=item.get("description"),
            sender=item.get("sender_name"),
        ))

    return Forecast(location=loc, provider="OpenWeatherMap One Call", current=current,
                    hours=hours, days=days, alerts=alerts, alerts_source="OpenWeatherMap",
                    utc_offset=offset)


class OpenWeatherMap(Provider):
    name = "openweathermap"
    title = "OpenWeatherMap"
    homepage = "https://openweathermap.org"
    max_days = 5
    step = 3
    has_uv = False
    alerts_mode = "alerts.onecall"
    needs_key = True
    key_env = ("WETTER_OPENWEATHERMAP_KEY", "OWM_API_KEY")

    def __init__(self, settings=None, lang="de", timeout=15):
        super().__init__(settings, lang, timeout)
        self.onecall = bool(self.settings.get("onecall", False))
        if self.onecall:
            self.max_days = 8
            self.step = 1
            self.has_uv = True

    @property
    def has_alerts(self) -> bool:
        return self.onecall

    def forecast(self, loc: Location, days: int) -> Forecast:
        key = self.api_key()
        base = (self.settings.get("url") or BASE).rstrip("/")
        common = {"lat": f"{loc.lat:.4f}", "lon": f"{loc.lon:.4f}", "appid": key,
                  "units": "metric", "lang": self.lang}
        if self.onecall:
            data = self.get(f"{base}/3.0/onecall", dict(common, exclude="minutely"), secrets=(key,))
            fc = parse_onecall(data, loc, self.lang)
            fc.provider = self.title + " (One Call)"
            return fc
        return self._free(loc, base, common, key)

    def alerts(self, loc: Location, utc_offset: int | None = None):
        if not self.onecall:
            return super().alerts(loc, utc_offset)
        return self.forecast(loc, 1).alerts

    def _free(self, loc: Location, base: str, common: dict, key: str) -> Forecast:
        cur = self.get(f"{base}/2.5/weather", common, secrets=(key,))
        fc_data = self.get(f"{base}/2.5/forecast", common, secrets=(key,))
        fc = parse_free(cur, fc_data, loc)
        fc.provider = self.title
        fc.notes.append(t("note.step", provider=self.title, n=3))
        fc.notes.append(t("note.no_uv", provider=self.title))
        return fc
