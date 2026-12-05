"""Einheitliche Wetterzustände und Abbildung der Codes der einzelnen Dienste."""

from __future__ import annotations

from collections import Counter

# Reihenfolge = Bedeutung (später = wichtiger), wird für Tageszusammenfassungen genutzt.
CONDITIONS = (
    "clear", "mostly_clear", "partly_cloudy", "cloudy", "wind", "fog",
    "drizzle", "showers", "rain", "snow_showers", "sleet", "snow",
    "heavy_rain", "freezing_rain", "hail", "thunderstorm",
)
RANK = {c: i for i, c in enumerate(CONDITIONS)}
PRECIP = frozenset(CONDITIONS[CONDITIONS.index("drizzle"):])

EMOJI_DAY = {
    "clear": "☀️", "mostly_clear": "🌤️", "partly_cloudy": "⛅", "cloudy": "☁️",
    "wind": "💨", "fog": "🌫️", "drizzle": "🌦️", "showers": "🌦️", "rain": "🌧️",
    "snow_showers": "🌨️", "sleet": "🌨️", "snow": "❄️", "heavy_rain": "🌧️",
    "freezing_rain": "🧊", "hail": "🧊", "thunderstorm": "⛈️",
}
EMOJI_NIGHT = {"clear": "🌙", "mostly_clear": "🌙", "partly_cloudy": "☁️"}

ASCII = {
    "clear": "(*)", "mostly_clear": "(*)", "partly_cloudy": "(~)", "cloudy": "~~~",
    "wind": ">>>", "fog": "===", "drizzle": "','", "showers": "/,/", "rain": "///",
    "snow_showers": "*,*", "sleet": "/*/", "snow": "***", "heavy_rain": "///",
    "freezing_rain": "/#/", "hail": "ooo", "thunderstorm": "/!/",
}


def icon(condition: str | None, is_day: bool | None, mode: str) -> str:
    if not condition or mode == "none":
        return ""
    if mode == "ascii":
        return ASCII.get(condition, "")
    if is_day is False and condition in EMOJI_NIGHT:
        return EMOJI_NIGHT[condition]
    return EMOJI_DAY.get(condition, "")


def dominant(conditions: list[str | None]) -> str | None:
    """Repräsentativer Zustand für einen Zeitraum.

    Niederschlag gewinnt, wenn er in mindestens ~1/6 der Werte vorkommt, sonst der
    häufigste trockene Zustand (bei Gleichstand der bedeutendere).
    """
    conds = [c for c in conditions if c in RANK]
    if not conds:
        return None
    precip = [c for c in conds if c in PRECIP]
    if precip and len(precip) >= max(1, len(conds) // 6):
        counts = Counter(precip)
        return max(counts, key=lambda c: (RANK[c], counts[c]))
    dry = [c for c in conds if c not in PRECIP] or conds
    counts = Counter(dry)
    return max(counts, key=lambda c: (counts[c], RANK[c]))


def from_wmo(code) -> str | None:
    """WMO-Wettercodes (Open-Meteo)."""
    try:
        code = int(code)
    except (TypeError, ValueError):
        return None
    if code == 0:
        return "clear"
    if code == 1:
        return "mostly_clear"
    if code == 2:
        return "partly_cloudy"
    if code == 3:
        return "cloudy"
    if code in (45, 48):
        return "fog"
    if code in (51, 53, 55):
        return "drizzle"
    if code in (56, 57, 66, 67):
        return "freezing_rain"
    if code in (61, 63):
        return "rain"
    if code == 65:
        return "heavy_rain"
    if code in (71, 73, 75, 77):
        return "snow"
    if code in (80, 81):
        return "showers"
    if code == 82:
        return "heavy_rain"
    if code in (85, 86):
        return "snow_showers"
    if code in (95, 96, 99):
        return "thunderstorm"
    return None


def from_owm(code) -> str | None:
    """OpenWeatherMap-Zustands-IDs."""
    try:
        code = int(code)
    except (TypeError, ValueError):
        return None
    if 200 <= code < 300:
        return "thunderstorm"
    if 300 <= code < 400:
        return "drizzle"
    if code in (500, 501):
        return "rain"
    if 502 <= code <= 504:
        return "heavy_rain"
    if code == 511:
        return "freezing_rain"
    if 520 <= code < 600:
        return "showers"
    if code in (600, 601, 602):
        return "snow"
    if 611 <= code <= 616:
        return "sleet"
    if 620 <= code < 700:
        return "snow_showers"
    if code in (771, 781):
        return "wind"
    if 700 <= code < 800:
        return "fog"
    if code == 800:
        return "clear"
    if code == 801:
        return "mostly_clear"
    if code == 802:
        return "partly_cloudy"
    if code in (803, 804):
        return "cloudy"
    return None


# World Weather Online Codes (wttr.in); WeatherAPI.com nutzt dieselbe Liste mit eigenen Nummern.
_WWO = {
    113: "clear", 116: "partly_cloudy", 119: "cloudy", 122: "cloudy", 143: "fog",
    176: "showers", 179: "snow_showers", 182: "sleet", 185: "freezing_rain",
    200: "thunderstorm", 227: "snow", 230: "snow", 248: "fog", 260: "fog",
    263: "drizzle", 266: "drizzle", 281: "freezing_rain", 284: "freezing_rain",
    293: "rain", 296: "rain", 299: "rain", 302: "rain", 305: "heavy_rain",
    308: "heavy_rain", 311: "freezing_rain", 314: "freezing_rain", 317: "sleet",
    320: "sleet", 323: "snow", 326: "snow", 329: "snow", 332: "snow", 335: "snow",
    338: "snow", 350: "sleet", 353: "showers", 356: "showers", 359: "heavy_rain",
    362: "sleet", 365: "sleet", 368: "snow_showers", 371: "snow_showers",
    374: "sleet", 377: "sleet", 386: "thunderstorm", 389: "thunderstorm",
    392: "thunderstorm", 395: "thunderstorm",
}

_WEATHERAPI_TO_WWO = {
    1000: 113, 1003: 116, 1006: 119, 1009: 122, 1030: 143, 1063: 176, 1066: 179,
    1069: 182, 1072: 185, 1087: 200, 1114: 227, 1117: 230, 1135: 248, 1147: 260,
    1150: 263, 1153: 266, 1168: 281, 1171: 284, 1180: 293, 1183: 296, 1186: 299,
    1189: 302, 1192: 305, 1195: 308, 1198: 311, 1201: 314, 1204: 317, 1207: 320,
    1210: 323, 1213: 326, 1216: 329, 1219: 332, 1222: 335, 1225: 338, 1237: 350,
    1240: 353, 1243: 356, 1246: 359, 1249: 362, 1252: 365, 1255: 368, 1258: 371,
    1261: 374, 1264: 377, 1273: 386, 1276: 389, 1279: 392, 1282: 395,
}


def from_wwo(code) -> str | None:
    try:
        return _WWO.get(int(code))
    except (TypeError, ValueError):
        return None


def from_weatherapi(code) -> str | None:
    try:
        return from_wwo(_WEATHERAPI_TO_WWO.get(int(code)))
    except (TypeError, ValueError):
        return None


def from_brightsky(icon_name, condition=None, precipitation=None) -> str | None:
    """Bright Sky liefert 'icon' (z. B. partly-cloudy-day) und 'condition' (z. B. rain)."""
    name = (icon_name or "").lower()
    if name.startswith("clear"):
        return "clear"
    if name.startswith("partly-cloudy"):
        return "partly_cloudy"
    mapping = {
        "cloudy": "cloudy", "fog": "fog", "wind": "wind", "sleet": "sleet",
        "snow": "snow", "hail": "hail", "thunderstorm": "thunderstorm",
    }
    if name in mapping:
        return mapping[name]
    if name == "rain" or (not name and condition == "rain"):
        if precipitation is not None and precipitation >= 4.0:
            return "heavy_rain"
        return "rain"
    cond = (condition or "").lower()
    if cond in mapping:
        return mapping[cond]
    if cond == "dry":
        return None
    return None
