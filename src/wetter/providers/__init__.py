from __future__ import annotations

from ..errors import WetterError
from ..i18n import t
from .base import Provider
from .brightsky import BrightSky
from .openmeteo import OpenMeteo
from .openweathermap import OpenWeatherMap
from .weatherapi import WeatherAPI
from .wttr import Wttr

PROVIDERS: dict[str, type[Provider]] = {
    p.name: p for p in (OpenMeteo, BrightSky, OpenWeatherMap, WeatherAPI, Wttr)
}

ALIASES = {
    "openmeteo": "open-meteo", "om": "open-meteo",
    "dwd": "brightsky", "bright-sky": "brightsky",
    "owm": "openweathermap",
    "weatherapi.com": "weatherapi", "wapi": "weatherapi",
    "wttr.in": "wttr", "wttrin": "wttr",
}


def get_provider(name: str) -> type[Provider]:
    key = str(name or "").strip().lower()
    key = ALIASES.get(key, key)
    if key not in PROVIDERS:
        raise WetterError(t("err.unknown_provider", name=name, available=", ".join(PROVIDERS)))
    return PROVIDERS[key]
