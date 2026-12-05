"""Translations (German/English) and language detection."""

from __future__ import annotations

import locale
import os

SUPPORTED = ("de", "en")

STRINGS: dict[str, dict[str, object]] = {
    "de": {
        # weather conditions
        "cond.clear": "Klar",
        "cond.mostly_clear": "Überwiegend klar",
        "cond.partly_cloudy": "Teilweise bewölkt",
        "cond.cloudy": "Bewölkt",
        "cond.wind": "Windig",
        "cond.fog": "Nebel",
        "cond.drizzle": "Nieselregen",
        "cond.showers": "Regenschauer",
        "cond.rain": "Regen",
        "cond.snow_showers": "Schneeschauer",
        "cond.sleet": "Schneeregen",
        "cond.snow": "Schnee",
        "cond.heavy_rain": "Starkregen",
        "cond.freezing_rain": "Gefrierender Regen",
        "cond.hail": "Hagel",
        "cond.thunderstorm": "Gewitter",
        "cond.unknown": "–",
        # calendar
        "weekdays": ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"],
        "months": ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"],
        "compass": ["N", "NO", "O", "SO", "S", "SW", "W", "NW"],
        "north": "N", "south": "S", "east": "O", "west": "W",
        "today": "Heute",
        "tomorrow": "Morgen",
        # sections and labels
        "source": "Quelle",
        "now": "Jetzt",
        "hourly": "Stündlich",
        "forecast": "Vorhersage",
        "temperature": "Temperatur",
        "feels_like": "gefühlt",
        "wind": "Wind",
        "from_dir": "aus",
        "gusts": "Böen",
        "precipitation": "Niederschlag",
        "precip_last_hour": "letzte Stunde",
        "humidity": "Luftfeuchte",
        "uv": "UV-Index",
        "uv_max_today": "max. heute",
        "sun": "Sonne",
        "daylight": "Tageslänge {h}:{m:02d} h",
        "polar_night": "Polarnacht",
        "midnight_sun": "Mitternachtssonne",
        "uv.low": "niedrig",
        "uv.moderate": "mäßig",
        "uv.high": "hoch",
        "uv.very_high": "sehr hoch",
        "uv.extreme": "extrem",
        "alerts.title": "Wetterwarnungen ({n})",
        "alerts.none": "Keine Wetterwarnungen ({source})",
        "alerts.unavailable": "Wetterwarnungen: für diesen Ort/Anbieter nicht verfügbar",
        "alerts.more": "… (vollständiger Text mit -v)",
        "alerts.instruction": "Hinweis",
        "sev.minor": "Wetterwarnung",
        "sev.moderate": "Markante Warnung",
        "sev.severe": "Unwetterwarnung",
        "sev.extreme": "Extremes Unwetter",
        "sev.unknown": "Warnung",
        # table headers
        "h.time": "Zeit",
        "h.day": "Tag",
        "h.temp": "Temp",
        "h.feels": "Gefühlt",
        "h.min": "Min",
        "h.max": "Max",
        "h.precip": "Nieders.",
        "h.prob": "Wahrsch.",
        "h.wind": "Wind",
        "h.gust": "Böen",
        "h.hum": "Feuchte",
        "h.uv": "UV",
        "h.sunrise": "Sonne ↑",
        "h.sunset": "↓",
        "h.weather": "Wetter",
        # notes
        "note.days_limited": "{provider} liefert höchstens {n} Tage.",
        "note.step": "{provider} liefert Stundenwerte nur in {n}-Stunden-Schritten.",
        "note.alerts_failed": "Wetterwarnungen konnten nicht abgerufen werden: {msg}",
        "note.alerts_no_support": "{provider} bietet keine Wetterwarnungen.",
        "note.no_uv": "{provider} liefert keinen UV-Index.",
        "note.sun_computed": "Sonnenauf- und -untergang berechnet.",
        "note.feels_computed": "Gefühlte Temperatur berechnet.",
        # errors
        "error": "Fehler",
        "err.network": "Netzwerkfehler bei {url}: {reason}",
        "err.http": "HTTP {status} von {url}",
        "err.badjson": "Ungültige Antwort von {url}",
        "err.not_found": "Ort nicht gefunden: {query}",
        "err.no_location": "Kein Ort angegeben und kein default_location in der Konfiguration ({path}) gesetzt.",
        "err.unknown_provider": "Unbekannter Wetterdienst: {name} (verfügbar: {available})",
        "err.key_missing": "{provider} benötigt einen API-Key. Trage ihn in der Konfiguration unter [providers.{name}] als api_key ein oder setze die Umgebungsvariable {env}.",
        "err.key_invalid": "{provider} hat den API-Key abgelehnt (HTTP {status}). Bitte api_key unter [providers.{name}] prüfen.",
        "err.no_data": "{provider} liefert keine Daten für diesen Ort.",
        "err.config": "Fehler in der Konfigurationsdatei {path}: {msg}",
        "err.config_missing": "Konfigurationsdatei nicht gefunden: {path}",
        "err.toml": "Zum Lesen der Konfiguration wird Python 3.11 oder neuer benötigt (tomllib).",
        "err.bad_value": "Ungültiger Wert für {key}: {value}",
        "err.alias_invalid": "Alias '{name}' ist ungültig: erwartet wird query = \"…\" oder lat/lon.",
        "err.alias_exists": "Alias '{name}' existiert bereits in {path}.",
        "err.alias_not_found": "Alias '{name}' ist nicht definiert (siehe wetter --list-aliases).",
        "err.alias_not_in_user_config": "Alias '{name}' steht nicht in {path} (z. B. nur in der systemweiten Konfiguration) und kann dort nicht entfernt werden.",
        "err.alias_remove_failed": "Alias '{name}' konnte nicht automatisch aus {path} entfernt werden ({msg}). Die Datei wurde nicht verändert; bitte von Hand bearbeiten.",
        "err.alias_needs_location": "--add-alias benötigt einen Ort, z. B.: wetter --add-alias home 10115",
        "err.search_needs_location": "--search benötigt einen Suchbegriff.",
        "err.coords": "Ungültige Koordinaten: {query}",
        "err.alerts_provider": "{provider} kann keine Wetterwarnungen liefern.",
        "err.location_failed": "{query}: {msg}",
        # management
        "config_written": "Beispielkonfiguration geschrieben: {path}",
        "config_exists": "Konfigurationsdatei existiert bereits: {path}",
        "alias_added": "Alias '{name}' → {label} gespeichert in {path}",
        "alias_removed": "Alias '{name}' entfernt aus {path}",
        "no_aliases": "Keine Aliase definiert. Beispiel: wetter --add-alias home 10115",
        "search.none": "Keine Treffer für: {query}",
        "providers.title": "Verfügbare Wetterdienste",
        "providers.key": "API-Key",
        "providers.days": "Tage",
        "providers.step": "Std.-Raster",
        "providers.alerts": "Warnungen",
        "providers.coverage": "Gebiet",
        "yes": "ja",
        "no": "nein",
        "optional": "optional",
        "cov.world": "weltweit",
        "cov.de": "Deutschland",
        "alerts.onecall": "nur One Call 3.0",
        "alerts.de_only": "nur DE",
        "default_marker": "(Standard)",
        # help
        "help.description": "Zeigt aktuelles Wetter, Stundenwerte, Vorhersage, Sonnenzeiten, UV-Index und Wetterwarnungen.",
        "help.epilog": (
            "Beispiele:\n"
            "  wetter Berlin\n"
            "  wetter 10115                 Postleitzahl (Land aus Konfiguration, Standard DE)\n"
            "  wetter \"AT-1010\" \"Paris, FR\"  mehrere Orte, Land explizit\n"
            "  wetter home -H 3 -s 3        Alias, Stundenwerte für 3 Tage im 3-h-Raster\n"
            "  wetter München -p brightsky  bestimmten Wetterdienst nutzen\n"
            "  wetter 52.52,13.41 --json    Koordinaten, Ausgabe als JSON\n"
            "\n"
            "Konfiguration: {path}\n"
            "Mit --init-config wird eine kommentierte Beispielkonfiguration angelegt."
        ),
        "help.locations": "Stadtname, Postleitzahl, Alias oder \"lat,lon\" (ohne Angabe: default_location)",
        "help.provider": "Wetterdienst: {names}",
        "help.days": "Anzahl Vorhersagetage inkl. heute",
        "help.hourly": "Tage mit Stundenwerten (0 = keine, 1 = nur heute)",
        "help.step": "Abstand der Stundenwerte in Stunden",
        "help.now": "nur aktuelles Wetter (und Warnungen) anzeigen",
        "help.country": "Land (ISO-Code, z. B. DE, AT, CH) für Postleitzahlen und Ortssuche",
        "help.units": "Einheitensystem: metric (°C, km/h, mm), imperial (°F, mph, in), uk (°C, mph, mm), si (°C, m/s, mm), auto (nach Land des Orts)",
        "help.temp_unit": "Temperatureinheit",
        "help.wind_unit": "Windeinheit",
        "help.precip_unit": "Niederschlagseinheit",
        "help.lang": "Sprache der Ausgabe",
        "help.alerts": "Quelle für Wetterwarnungen: auto, none oder ein Wetterdienst",
        "help.no_alerts": "keine Wetterwarnungen abrufen",
        "help.json": "Ausgabe als JSON (Werte immer in °C, km/h, mm)",
        "help.color": "Farbausgabe",
        "help.no_color": "Farben abschalten (wie --color never)",
        "help.icons": "Wetter-Symbole",
        "help.verbose": "Warnungstexte vollständig anzeigen",
        "help.config": "Pfad zur Konfigurationsdatei",
        "help.init_config": "kommentierte Beispielkonfiguration anlegen",
        "help.config_path": "Pfad der Konfigurationsdatei anzeigen",
        "help.list_providers": "verfügbare Wetterdienste anzeigen",
        "help.list_aliases": "definierte Aliase anzeigen",
        "help.add_alias": "angegebenen Ort unter NAME als Alias speichern",
        "help.remove_alias": "Alias NAME aus der Benutzerkonfiguration entfernen",
        "help.search": "Orte suchen und Treffer auflisten (zum Prüfen vor dem Speichern als Alias)",
        "help.version": "Version anzeigen",
        "group.units": "Einheiten und Sprache",
        "group.output": "Ausgabe",
        "group.admin": "Konfiguration und Verwaltung",
    },
    "en": {
        "cond.clear": "Clear",
        "cond.mostly_clear": "Mostly clear",
        "cond.partly_cloudy": "Partly cloudy",
        "cond.cloudy": "Cloudy",
        "cond.wind": "Windy",
        "cond.fog": "Fog",
        "cond.drizzle": "Drizzle",
        "cond.showers": "Rain showers",
        "cond.rain": "Rain",
        "cond.snow_showers": "Snow showers",
        "cond.sleet": "Sleet",
        "cond.snow": "Snow",
        "cond.heavy_rain": "Heavy rain",
        "cond.freezing_rain": "Freezing rain",
        "cond.hail": "Hail",
        "cond.thunderstorm": "Thunderstorm",
        "cond.unknown": "–",
        "weekdays": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "compass": ["N", "NE", "E", "SE", "S", "SW", "W", "NW"],
        "north": "N", "south": "S", "east": "E", "west": "W",
        "today": "Today",
        "tomorrow": "Tomorrow",
        "source": "Source",
        "now": "Now",
        "hourly": "Hourly",
        "forecast": "Forecast",
        "temperature": "Temperature",
        "feels_like": "feels like",
        "wind": "Wind",
        "from_dir": "from",
        "gusts": "gusts",
        "precipitation": "Precipitation",
        "precip_last_hour": "last hour",
        "humidity": "Humidity",
        "uv": "UV index",
        "uv_max_today": "max today",
        "sun": "Sun",
        "daylight": "daylight {h}:{m:02d} h",
        "polar_night": "Polar night",
        "midnight_sun": "Midnight sun",
        "uv.low": "low",
        "uv.moderate": "moderate",
        "uv.high": "high",
        "uv.very_high": "very high",
        "uv.extreme": "extreme",
        "alerts.title": "Weather warnings ({n})",
        "alerts.none": "No weather warnings ({source})",
        "alerts.unavailable": "Weather warnings: not available for this location/provider",
        "alerts.more": "… (full text with -v)",
        "alerts.instruction": "Advice",
        "sev.minor": "Minor",
        "sev.moderate": "Moderate",
        "sev.severe": "Severe",
        "sev.extreme": "Extreme",
        "sev.unknown": "Warning",
        "h.time": "Time",
        "h.day": "Day",
        "h.temp": "Temp",
        "h.feels": "Feels",
        "h.min": "Min",
        "h.max": "Max",
        "h.precip": "Precip",
        "h.prob": "Prob.",
        "h.wind": "Wind",
        "h.gust": "Gusts",
        "h.hum": "Humid.",
        "h.uv": "UV",
        "h.sunrise": "Sun ↑",
        "h.sunset": "↓",
        "h.weather": "Weather",
        "note.days_limited": "{provider} provides at most {n} days.",
        "note.step": "{provider} provides hourly values only in {n}-hour steps.",
        "note.alerts_failed": "Could not fetch weather warnings: {msg}",
        "note.alerts_no_support": "{provider} does not provide weather warnings.",
        "note.no_uv": "{provider} does not provide a UV index.",
        "note.sun_computed": "Sunrise and sunset calculated.",
        "note.feels_computed": "Feels-like temperature calculated.",
        "error": "Error",
        "err.network": "Network error for {url}: {reason}",
        "err.http": "HTTP {status} from {url}",
        "err.badjson": "Invalid response from {url}",
        "err.not_found": "Location not found: {query}",
        "err.no_location": "No location given and no default_location set in the configuration ({path}).",
        "err.unknown_provider": "Unknown weather provider: {name} (available: {available})",
        "err.key_missing": "{provider} needs an API key. Set api_key under [providers.{name}] in the configuration or set the environment variable {env}.",
        "err.key_invalid": "{provider} rejected the API key (HTTP {status}). Please check api_key under [providers.{name}].",
        "err.no_data": "{provider} has no data for this location.",
        "err.config": "Error in configuration file {path}: {msg}",
        "err.config_missing": "Configuration file not found: {path}",
        "err.toml": "Reading the configuration requires Python 3.11 or newer (tomllib).",
        "err.bad_value": "Invalid value for {key}: {value}",
        "err.alias_invalid": "Alias '{name}' is invalid: expected query = \"…\" or lat/lon.",
        "err.alias_exists": "Alias '{name}' already exists in {path}.",
        "err.alias_not_found": "Alias '{name}' is not defined (see wetter --list-aliases).",
        "err.alias_not_in_user_config": "Alias '{name}' is not in {path} (e.g. only in the system-wide configuration) and cannot be removed there.",
        "err.alias_remove_failed": "Alias '{name}' could not be removed from {path} automatically ({msg}). The file was not changed; please edit it by hand.",
        "err.alias_needs_location": "--add-alias needs a location, e.g.: wetter --add-alias home 10115",
        "err.search_needs_location": "--search needs a search term.",
        "err.coords": "Invalid coordinates: {query}",
        "err.alerts_provider": "{provider} cannot provide weather warnings.",
        "err.location_failed": "{query}: {msg}",
        "config_written": "Example configuration written: {path}",
        "config_exists": "Configuration file already exists: {path}",
        "alias_added": "Alias '{name}' → {label} saved in {path}",
        "alias_removed": "Alias '{name}' removed from {path}",
        "no_aliases": "No aliases defined. Example: wetter --add-alias home 10115",
        "search.none": "No results for: {query}",
        "providers.title": "Available weather providers",
        "providers.key": "API key",
        "providers.days": "Days",
        "providers.step": "Step",
        "providers.alerts": "Warnings",
        "providers.coverage": "Coverage",
        "yes": "yes",
        "no": "no",
        "optional": "optional",
        "cov.world": "worldwide",
        "cov.de": "Germany",
        "alerts.onecall": "One Call 3.0 only",
        "alerts.de_only": "DE only",
        "default_marker": "(default)",
        "help.description": "Shows current weather, hourly values, forecast, sun times, UV index and weather warnings.",
        "help.epilog": (
            "Examples:\n"
            "  wetter Berlin\n"
            "  wetter 10115                 postal code (country from configuration, default DE)\n"
            "  wetter \"AT-1010\" \"Paris, FR\"  several locations, explicit country\n"
            "  wetter home -H 3 -s 3        alias, hourly values for 3 days in 3-hour steps\n"
            "  wetter Munich -p brightsky   use a specific provider\n"
            "  wetter 52.52,13.41 --json    coordinates, JSON output\n"
            "\n"
            "Configuration: {path}\n"
            "--init-config creates a commented example configuration."
        ),
        "help.locations": "city name, postal code, alias or \"lat,lon\" (default: default_location)",
        "help.provider": "weather provider: {names}",
        "help.days": "number of forecast days including today",
        "help.hourly": "days with hourly values (0 = none, 1 = today only)",
        "help.step": "interval of hourly values in hours",
        "help.now": "show current weather (and warnings) only",
        "help.country": "country (ISO code, e.g. DE, AT, US) for postal codes and location search",
        "help.units": "unit system: metric (°C, km/h, mm), imperial (°F, mph, in), uk (°C, mph, mm), si (°C, m/s, mm), auto (by the location's country)",
        "help.temp_unit": "temperature unit",
        "help.wind_unit": "wind speed unit",
        "help.precip_unit": "precipitation unit",
        "help.lang": "output language",
        "help.alerts": "source for weather warnings: auto, none or a provider",
        "help.no_alerts": "do not fetch weather warnings",
        "help.json": "JSON output (values always in °C, km/h, mm)",
        "help.color": "colored output",
        "help.no_color": "disable colors (same as --color never)",
        "help.icons": "weather icons",
        "help.verbose": "show full warning texts",
        "help.config": "path to the configuration file",
        "help.init_config": "create a commented example configuration",
        "help.config_path": "show the configuration file path",
        "help.list_providers": "list available weather providers",
        "help.list_aliases": "list defined aliases",
        "help.add_alias": "save the given location as alias NAME",
        "help.remove_alias": "remove alias NAME from the user configuration",
        "help.search": "search locations and list the matches (to check before saving an alias)",
        "help.version": "show version",
        "group.units": "units and language",
        "group.output": "output",
        "group.admin": "configuration and management",
    },
}

_lang = "de"


def set_language(lang: str) -> None:
    global _lang
    _lang = lang if lang in STRINGS else "en"


def get_language() -> str:
    return _lang


def t(key: str, **kwargs) -> str:
    value = STRINGS[_lang].get(key)
    if value is None:
        value = STRINGS["en"].get(key, key)
    if kwargs and isinstance(value, str):
        try:
            return value.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            return value
    return value  # type: ignore[return-value]


def tl(key: str) -> list:
    value = STRINGS[_lang].get(key) or STRINGS["en"][key]
    return list(value)  # type: ignore[arg-type]


def system_language() -> str:
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        value = os.environ.get(var)
        if value and value not in ("C", "POSIX", "C.UTF-8"):
            code = value.split(":")[0][:2].lower()
            return code if code in SUPPORTED else "en"
    try:
        loc = (locale.getlocale()[0] or "").lower()
    except (ValueError, TypeError):
        loc = ""
    if loc.startswith(("de", "german")):
        return "de"
    if loc:
        return "en"
    return "de"


def resolve_language(value: str | None) -> str:
    value = (value or "auto").strip().lower()
    if value == "auto":
        return system_language()
    return value if value in SUPPORTED else "en"
