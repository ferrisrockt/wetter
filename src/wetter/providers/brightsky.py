"""Bright Sky (https://brightsky.dev) – freie JSON-API für Daten des Deutschen Wetterdienstes.

Vorhersage (MOSMIX) und Beobachtungen stündlich, amtliche DWD-Warnungen.
Kein UV-Index und keine Sonnenzeiten (Sonnenzeiten werden berechnet).
"""

from __future__ import annotations

from datetime import timedelta

from ..conditions import from_brightsky
from ..errors import HttpError, WetterError
from ..i18n import t
from ..model import Alert, Current, Forecast, Hour, Location
from ..util import fnum, location_now, naive_local, parse_iso
from .base import Provider, normalize_severity

BASE = "https://api.brightsky.dev"


def _is_day(icon) -> bool | None:
    icon = str(icon or "")
    if icon.endswith("-day"):
        return True
    if icon.endswith("-night"):
        return False
    return None


def parse_weather(data: dict, loc: Location) -> tuple[list[Hour], int | None]:
    hours: list[Hour] = []
    offset = None
    for rec in data.get("weather") or []:
        stamp = parse_iso(rec.get("timestamp"))
        if stamp is None:
            continue
        if offset is None and stamp.utcoffset() is not None:
            offset = int(stamp.utcoffset().total_seconds())
        precip = fnum(rec.get("precipitation"))
        hours.append(Hour(
            time=stamp.replace(tzinfo=None),
            temperature=fnum(rec.get("temperature")),
            humidity=fnum(rec.get("relative_humidity")),
            precipitation=precip,
            precip_prob=fnum(rec.get("precipitation_probability")),
            wind_speed=fnum(rec.get("wind_speed")),
            wind_gust=fnum(rec.get("wind_gust_speed")),
            wind_dir=fnum(rec.get("wind_direction")),
            condition=from_brightsky(rec.get("icon"), rec.get("condition"), precip),
            description=rec.get("condition"),
            is_day=_is_day(rec.get("icon")),
        ))
    return hours, offset


def parse_current(data: dict) -> Current | None:
    rec = data.get("weather") if isinstance(data, dict) else None
    if not isinstance(rec, dict):
        return None
    stamp = parse_iso(rec.get("timestamp"))
    precip = fnum(rec.get("precipitation_60"))
    return Current(
        time=stamp.replace(tzinfo=None) if stamp else None,
        temperature=fnum(rec.get("temperature")),
        humidity=fnum(rec.get("relative_humidity")),
        precipitation=precip,
        wind_speed=fnum(rec.get("wind_speed_10") if rec.get("wind_speed_10") is not None
                        else rec.get("wind_speed_30")),
        wind_gust=fnum(rec.get("wind_gust_speed_10") if rec.get("wind_gust_speed_10") is not None
                       else rec.get("wind_gust_speed_30")),
        wind_dir=fnum(rec.get("wind_direction_10") if rec.get("wind_direction_10") is not None
                      else rec.get("wind_direction_30")),
        condition=from_brightsky(rec.get("icon"), rec.get("condition"), precip),
        description=rec.get("condition"),
        is_day=_is_day(rec.get("icon")),
    )


def parse_alerts(data: dict, lang: str, utc_offset: int | None) -> list[Alert]:
    suffix = "de" if lang == "de" else "en"
    alerts = []
    for rec in data.get("alerts") or []:
        title = rec.get(f"headline_{suffix}") or rec.get(f"event_{suffix}") or rec.get("headline_de") or "?"
        start = parse_iso(rec.get("onset") or rec.get("effective"))
        end = parse_iso(rec.get("expires"))
        alerts.append(Alert(
            title=str(title),
            severity=normalize_severity(rec.get("severity")),
            start=naive_local(start, utc_offset),
            end=naive_local(end, utc_offset),
            description=rec.get(f"description_{suffix}") or rec.get("description_de"),
            instruction=rec.get(f"instruction_{suffix}") or rec.get("instruction_de"),
            sender="DWD",
        ))
    return alerts


class BrightSky(Provider):
    name = "brightsky"
    title = "Bright Sky (DWD)"
    homepage = "https://brightsky.dev"
    max_days = 10
    has_uv = False
    alerts_mode = "alerts.de_only"
    coverage = "cov.de"

    @property
    def has_alerts(self) -> bool:
        return True

    def _tz(self, loc: Location) -> str:
        return loc.timezone or "Europe/Berlin"

    def _get(self, path: str, params: dict):
        url = self.settings.get("url") or BASE
        try:
            return self.get(url.rstrip("/") + path, params)
        except HttpError as exc:
            if exc.status in (400, 404):
                raise WetterError(t("err.no_data", provider=self.title)) from None
            raise

    def forecast(self, loc: Location, days: int) -> Forecast:
        tz = self._tz(loc)
        today = location_now(None, tz).date()
        params = {
            "lat": f"{loc.lat:.4f}", "lon": f"{loc.lon:.4f}", "tz": tz,
            "date": today.isoformat(),
            "last_date": (today + timedelta(days=max(1, min(days, self.max_days)))).isoformat(),
        }
        data = self._get("/weather", params)
        hours, offset = parse_weather(data, loc)
        if not hours:
            raise WetterError(t("err.no_data", provider=self.title))
        try:
            current = parse_current(self._get("/current_weather",
                                              {"lat": params["lat"], "lon": params["lon"], "tz": tz}))
        except WetterError:
            current = None  # Stundenwert wird später als aktuelles Wetter genutzt
        if not loc.timezone:
            loc.timezone = tz
        fc = Forecast(location=loc, provider=self.title, current=current, hours=hours,
                      utc_offset=offset)
        fc.notes.append(t("note.no_uv", provider=self.title))
        return fc

    def alerts(self, loc: Location, utc_offset: int | None = None) -> list[Alert]:
        data = self._get("/alerts", {"lat": f"{loc.lat:.4f}", "lon": f"{loc.lon:.4f}",
                                     "tz": self._tz(loc)})
        return parse_alerts(data, self.lang, utc_offset)
