"""Einheiten, Voreinstellungen pro Land und Umrechnung."""

from __future__ import annotations

from dataclasses import dataclass

from .errors import WetterError
from .i18n import t

TEMPERATURE_UNITS = ("C", "F")
WIND_UNITS = ("km/h", "m/s", "mph", "kn", "bft")
PRECIP_UNITS = ("mm", "in")


@dataclass(frozen=True)
class Units:
    temperature: str = "C"
    wind: str = "km/h"
    precipitation: str = "mm"


PRESETS = {
    "metric": Units("C", "km/h", "mm"),
    "si": Units("C", "m/s", "mm"),
    "imperial": Units("F", "mph", "in"),
    "uk": Units("C", "mph", "mm"),
}

# Für units = "auto": Einheitensystem nach Land des abgefragten Orts.
COUNTRY_PRESETS = {
    "US": "imperial", "LR": "imperial", "MM": "imperial",
    "PR": "imperial", "GU": "imperial", "VI": "imperial", "AS": "imperial", "MP": "imperial",
    "GB": "uk", "IM": "uk", "JE": "uk", "GG": "uk",
}

_WIND_ALIASES = {"kmh": "km/h", "kph": "km/h", "km/h": "km/h", "ms": "m/s", "m/s": "m/s",
                 "mph": "mph", "kn": "kn", "kt": "kn", "knots": "kn", "bft": "bft",
                 "beaufort": "bft"}


def _norm_temp(value: str) -> str:
    v = str(value).strip().upper().replace("°", "")
    if v in ("C", "CELSIUS"):
        return "C"
    if v in ("F", "FAHRENHEIT"):
        return "F"
    raise WetterError(t("err.bad_value", key="temperature", value=value))


def _norm_wind(value: str) -> str:
    v = _WIND_ALIASES.get(str(value).strip().lower())
    if not v:
        raise WetterError(t("err.bad_value", key="wind", value=value))
    return v


def _norm_precip(value: str) -> str:
    v = str(value).strip().lower()
    if v in ("mm",):
        return "mm"
    if v in ("in", "inch", "inches"):
        return "in"
    raise WetterError(t("err.bad_value", key="precipitation", value=value))


def resolve_units(preset: str, country: str | None, temperature=None, wind=None,
                  precipitation=None) -> Units:
    name = (preset or "metric").strip().lower()
    if name == "auto":
        name = COUNTRY_PRESETS.get((country or "").upper(), "metric")
    if name not in PRESETS:
        raise WetterError(t("err.bad_value", key="units", value=preset))
    base = PRESETS[name]
    return Units(
        temperature=_norm_temp(temperature) if temperature else base.temperature,
        wind=_norm_wind(wind) if wind else base.wind,
        precipitation=_norm_precip(precipitation) if precipitation else base.precipitation,
    )


def convert_temp(celsius: float, unit: str) -> float:
    return celsius * 9.0 / 5.0 + 32.0 if unit == "F" else celsius


_BEAUFORT_LIMITS = (1, 6, 12, 20, 29, 39, 50, 62, 75, 89, 103, 118)  # km/h, Obergrenzen


def convert_wind(kmh: float, unit: str) -> float:
    if unit == "m/s":
        return kmh / 3.6
    if unit == "mph":
        return kmh / 1.609344
    if unit == "kn":
        return kmh / 1.852
    if unit == "bft":
        for force, limit in enumerate(_BEAUFORT_LIMITS):
            if kmh < limit:
                return float(force)
        return 12.0
    return kmh


def convert_precip(mm: float, unit: str) -> float:
    return mm / 25.4 if unit == "in" else mm


def wind_label(unit: str) -> str:
    return {"bft": "Bft"}.get(unit, unit)


def temp_label(unit: str) -> str:
    return "°F" if unit == "F" else "°C"
