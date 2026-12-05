"""Ortssuche: Stadtname, Postleitzahl oder Koordinaten -> Location.

Dienste: Open-Meteo Geocoding (Namen, auch PLZ) und Nominatim/OpenStreetMap
(strukturierte PLZ-Suche, Freitext). Treffer werden lokal zwischengespeichert.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from .errors import WetterError
from .i18n import t
from .model import Location
from .net import get_json

OPEN_METEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

COORD_RE = re.compile(r"^\s*(-?\d{1,2}(?:\.\d+)?)\s*[,; ]\s*(-?\d{1,3}(?:\.\d+)?)\s*$")
# "10115", "DE-10115", "DE 10115", "10115 DE", "10115,de", "SW1A 1AA"
POSTCODE_RE = re.compile(
    r"^(?:(?P<cc1>[A-Za-z]{2})[- ])?"
    r"(?P<code>\d{3,6}(?:-\d{3,4})?|[A-Za-z]{1,2}\d[A-Za-z\d]?\s*\d[A-Za-z]{2})"
    r"(?:\s*[, ]\s*(?P<cc2>[A-Za-z]{2}))?$"
)
COUNTRY_SUFFIX_RE = re.compile(r"^(?P<name>.+?)\s*,\s*(?P<cc>[A-Za-z]{2})$")


def parse_coords(text: str):
    m = COORD_RE.match(text)
    if not m:
        return None
    lat, lon = float(m.group(1)), float(m.group(2))
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise WetterError(t("err.coords", query=text))
    return lat, lon


def parse_postcode(text: str):
    """(code, country oder None) wenn `text` wie eine Postleitzahl aussieht."""
    m = POSTCODE_RE.match(text.strip())
    if not m:
        return None
    cc = m.group("cc1") or m.group("cc2")
    return m.group("code").upper(), cc.upper() if cc else None


def split_country(text: str):
    """'Paris, FR' -> ('Paris', 'FR'); sonst (text, None)."""
    m = COUNTRY_SUFFIX_RE.match(text.strip())
    if m:
        return m.group("name").strip(), m.group("cc").upper()
    return text.strip(), None


def from_open_meteo(item: dict, postcode: str | None = None) -> Location:
    return Location(
        name=item.get("name") or "?",
        lat=float(item["latitude"]),
        lon=float(item["longitude"]),
        country_code=(item.get("country_code") or "").upper() or None,
        region=item.get("admin1"),
        country=item.get("country"),
        timezone=item.get("timezone"),
        postcode=postcode,
    )


def from_nominatim(item: dict, postcode: str | None = None) -> Location:
    addr = item.get("address") or {}
    place = None
    for key in ("city", "town", "village", "municipality", "hamlet", "suburb", "city_district", "county"):
        if addr.get(key):
            place = addr[key]
            break
    name = place or item.get("name") or str(item.get("display_name", "?")).split(",")[0]
    return Location(
        name=name,
        lat=float(item["lat"]),
        lon=float(item["lon"]),
        country_code=(addr.get("country_code") or "").upper() or None,
        region=addr.get("state") or addr.get("region"),
        country=addr.get("country"),
        postcode=postcode or None,
    )


class Geocoder:
    def __init__(self, mode: str = "auto", lang: str = "de", default_country: str | None = "DE",
                 timeout: float = 15, cache_dir: Path | None = None):
        self.mode = (mode or "auto").lower()
        if self.mode not in ("auto", "open-meteo", "nominatim"):
            raise WetterError(t("err.bad_value", key="geocoder", value=mode))
        self.lang = lang
        self.default_country = (default_country or "").upper() or None
        self.timeout = timeout
        self.cache_file = cache_dir / "geocode.json" if cache_dir else None
        self._cache: dict | None = None
        self._last_nominatim = 0.0

    # ---- Cache ---------------------------------------------------------
    def _load_cache(self) -> dict:
        if self._cache is None:
            self._cache = {}
            if self.cache_file and self.cache_file.is_file():
                try:
                    data = json.loads(self.cache_file.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        self._cache = data
                except (OSError, ValueError):
                    pass
        return self._cache

    def _save_cache(self) -> None:
        if not self.cache_file or self._cache is None:
            return
        try:
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.cache_file.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._cache, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self.cache_file)
        except OSError:
            pass

    # ---- Dienste -------------------------------------------------------
    def _open_meteo(self, name: str, country: str | None, limit: int, postcode: str | None = None):
        params = {"name": name, "count": max(limit, 1), "language": self.lang, "format": "json"}
        if country:
            params["countryCode"] = country
        data = get_json(OPEN_METEO_URL, params, timeout=self.timeout)
        results = data.get("results") or [] if isinstance(data, dict) else []
        return [from_open_meteo(r, postcode) for r in results
                if r.get("latitude") is not None and r.get("longitude") is not None]

    def _nominatim(self, params: dict, limit: int, postcode: str | None = None):
        # Nutzungsrichtlinie: höchstens eine Anfrage pro Sekunde
        wait = 1.0 - (time.monotonic() - self._last_nominatim)
        if wait > 0:
            time.sleep(wait)
        self._last_nominatim = time.monotonic()
        params = dict(params, format="jsonv2", addressdetails=1, limit=max(limit, 1))
        params["accept-language"] = self.lang
        data = get_json(NOMINATIM_URL, params, timeout=self.timeout)
        results = data if isinstance(data, list) else []
        return [from_nominatim(r, postcode) for r in results if r.get("lat") and r.get("lon")]

    # ---- Öffentliche API ----------------------------------------------
    def search(self, query: str, country: str | None = None, limit: int = 10) -> list[Location]:
        query = query.strip()
        coords = parse_coords(query)
        if coords:
            lat, lon = coords
            return [Location(name=f"{lat:.4f}, {lon:.4f}", lat=lat, lon=lon)]

        postcode = parse_postcode(query)
        attempts = []
        if postcode:
            code, cc = postcode
            cc = cc or (country or "").upper() or self.default_country
            nominatim_params = {"postalcode": code}
            if cc:
                nominatim_params["countrycodes"] = cc.lower()
            attempts = [
                ("nominatim", lambda: self._nominatim(nominatim_params, limit, code)),
                ("open-meteo", lambda: self._open_meteo(code, cc, limit, code)),
            ]
        else:
            name, cc = split_country(query)
            cc = cc or ((country or "").upper() or None)
            nominatim_params = {"q": name}
            if cc:
                nominatim_params["countrycodes"] = cc.lower()
            attempts = [
                ("open-meteo", lambda: self._open_meteo(name, cc, limit)),
                ("nominatim", lambda: self._nominatim(nominatim_params, limit)),
            ]
        if self.mode != "auto":
            attempts = [a for a in attempts if a[0] == self.mode]

        last_error: WetterError | None = None
        for _, attempt in attempts:
            try:
                results = attempt()
            except WetterError as exc:
                last_error = exc
                continue
            if results:
                return results[:limit]
        if last_error is not None:
            raise last_error
        return []

    def resolve(self, query: str, country: str | None = None) -> Location:
        query = query.strip()
        coords = parse_coords(query)
        if coords:
            lat, lon = coords
            return Location(name=f"{lat:.4f}, {lon:.4f}", lat=lat, lon=lon)
        key = "|".join((self.mode, query.lower(), (country or "").upper(),
                        self.default_country or "", self.lang))
        cache = self._load_cache()
        if key in cache:
            try:
                return Location.from_dict(cache[key])
            except (TypeError, ValueError):
                pass
        results = self.search(query, country, limit=1)
        if not results:
            raise WetterError(t("err.not_found", query=query))
        loc = results[0]
        cache[key] = loc.to_dict()
        self._save_cache()
        return loc
