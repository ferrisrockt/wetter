"""Einheitliches Datenmodell, auf das alle Wetterdienste abgebildet werden.

Interne Einheiten: °C, km/h, mm, %, Grad (Windrichtung, aus der der Wind kommt).
Alle Zeiten sind lokale Ortszeiten des abgefragten Orts ohne tzinfo.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from datetime import date, datetime

from .util import location_now


@dataclass
class Location:
    name: str
    lat: float
    lon: float
    country_code: str | None = None
    region: str | None = None
    country: str | None = None
    timezone: str | None = None
    postcode: str | None = None

    def label(self) -> str:
        first = self.name
        if self.postcode and self.postcode not in first:
            first = f"{self.postcode} {first}"
        parts: list[str] = []
        for part in (first, self.region, self.country or self.country_code):
            if part and part not in parts:
                parts.append(part)
        return ", ".join(parts)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Location":
        names = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in names})


@dataclass
class Current:
    time: datetime | None = None
    temperature: float | None = None
    feels_like: float | None = None
    humidity: float | None = None
    precipitation: float | None = None
    wind_speed: float | None = None
    wind_gust: float | None = None
    wind_dir: float | None = None
    uv: float | None = None
    condition: str | None = None
    description: str | None = None
    is_day: bool | None = None


@dataclass
class Hour:
    time: datetime
    temperature: float | None = None
    feels_like: float | None = None
    humidity: float | None = None
    precipitation: float | None = None
    precip_prob: float | None = None
    wind_speed: float | None = None
    wind_gust: float | None = None
    wind_dir: float | None = None
    uv: float | None = None
    condition: str | None = None
    description: str | None = None
    is_day: bool | None = None


@dataclass
class Day:
    date: date
    temp_min: float | None = None
    temp_max: float | None = None
    precipitation: float | None = None
    precip_prob: float | None = None
    wind_max: float | None = None
    wind_gust_max: float | None = None
    wind_dir: float | None = None
    humidity: float | None = None
    uv_max: float | None = None
    sunrise: datetime | None = None
    sunset: datetime | None = None
    sun_note: str | None = None  # "polar_night" | "midnight_sun"
    condition: str | None = None
    description: str | None = None


@dataclass
class Alert:
    title: str
    severity: str | None = None  # minor | moderate | severe | extreme
    start: datetime | None = None
    end: datetime | None = None
    description: str | None = None
    instruction: str | None = None
    sender: str | None = None


@dataclass
class Forecast:
    location: Location
    provider: str
    current: Current | None = None
    hours: list[Hour] = field(default_factory=list)
    days: list[Day] = field(default_factory=list)
    alerts: list[Alert] = field(default_factory=list)
    alerts_source: str | None = None  # None = Warnungen nicht verfügbar
    utc_offset: int | None = None
    hourly_step: int = 1
    notes: list[str] = field(default_factory=list)

    def now(self) -> datetime:
        return location_now(self.utc_offset, self.location.timezone)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["units"] = {
            "temperature": "°C",
            "wind": "km/h",
            "precipitation": "mm",
            "humidity": "%",
            "precip_prob": "%",
        }
        return data
