"""Laden der TOML-Konfiguration, Einstellungs-Auflösung und Aliase."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

from .errors import WetterError
from .i18n import t
from .model import Location
from .paths import system_config_path, user_config_path

try:
    import tomllib  # Python 3.11+
except ImportError:  # pragma: no cover
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ImportError:
        tomllib = None  # type: ignore[assignment]

DEFAULTS: dict = {
    "provider": "open-meteo",
    "language": "auto",
    "units": "metric",
    "temperature": None,
    "wind": None,
    "precipitation": None,
    "country": "DE",
    "default_location": None,
    "days": 5,
    "hourly_days": 1,
    "hourly_step": 1,
    "alerts": "auto",
    "color": "auto",
    "icons": "auto",
    "geocoder": "auto",
    "cache": True,
    "timeout": 15,
}

INT_KEYS = ("days", "hourly_days", "hourly_step", "timeout")
# Schlüssel, die ein Alias bzw. [countries.XX] überschreiben darf
OVERRIDE_KEYS = tuple(k for k in DEFAULTS if k != "default_location")
ALIAS_LOCATION_KEYS = ("query", "lat", "lon", "name", "region", "timezone", "postcode")


@dataclass
class Config:
    files: list[Path] = field(default_factory=list)
    user_path: Path = field(default_factory=user_config_path)
    general: dict = field(default_factory=dict)
    aliases: dict = field(default_factory=dict)
    providers: dict = field(default_factory=dict)
    countries: dict = field(default_factory=dict)

    def provider_settings(self, name: str) -> dict:
        value = self.providers.get(name)
        return dict(value) if isinstance(value, dict) else {}

    def find_alias(self, name: str):
        key = name.strip().lower()
        for alias, entry in self.aliases.items():
            if alias.lower() == key:
                return alias, entry
        return None, None


def _deep_merge(base: dict, extra: dict) -> dict:
    out = dict(base)
    for key, value in extra.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def _read_toml(path: Path) -> dict:
    if tomllib is None:
        raise WetterError(t("err.toml"))
    try:
        with path.open("rb") as fh:
            return tomllib.load(fh)
    except OSError as exc:
        raise WetterError(t("err.config", path=path, msg=exc.strerror or exc)) from None
    except tomllib.TOMLDecodeError as exc:
        raise WetterError(t("err.config", path=path, msg=exc)) from None


def load(path: str | None = None) -> Config:
    cfg = Config()
    if path:
        explicit = Path(path).expanduser()
        if not explicit.is_file():
            raise WetterError(t("err.config_missing", path=explicit))
        cfg.user_path = explicit
        candidates = [explicit]
    else:
        system = system_config_path()
        candidates = [p for p in (system, cfg.user_path) if p is not None]
    merged: dict = {}
    for candidate in candidates:
        if candidate.is_file():
            merged = _deep_merge(merged, _read_toml(candidate))
            cfg.files.append(candidate)
    for section in ("general", "aliases", "providers", "countries"):
        value = merged.get(section, {})
        if not isinstance(value, dict):
            raise WetterError(t("err.config", path=cfg.user_path, msg=f"[{section}]"))
        setattr(cfg, section, value)
    cfg.countries = {str(k).upper(): v for k, v in cfg.countries.items() if isinstance(v, dict)}
    return cfg


def effective(cfg: Config, country: str | None = None, alias_over: dict | None = None,
              cli_over: dict | None = None) -> dict:
    """Effektive Einstellungen: Defaults < [general] < [countries.XX] < Alias < CLI."""
    settings = dict(DEFAULTS)
    settings.update({k: v for k, v in cfg.general.items() if k in DEFAULTS})
    if country:
        per_country = cfg.countries.get(country.upper(), {})
        settings.update({k: v for k, v in per_country.items() if k in OVERRIDE_KEYS})
    if alias_over:
        settings.update({k: v for k, v in alias_over.items() if k in OVERRIDE_KEYS})
    if cli_over:
        settings.update({k: v for k, v in cli_over.items() if v is not None})
    for key in INT_KEYS:
        try:
            settings[key] = int(settings[key])
        except (TypeError, ValueError):
            raise WetterError(t("err.bad_value", key=key, value=settings[key])) from None
    if settings["hourly_step"] < 1:
        settings["hourly_step"] = 1
    return settings


def example_config() -> str:
    return resources.files("wetter").joinpath("config.example.toml").read_text(encoding="utf-8")


def init_config(path: Path) -> bool:
    """Schreibt die Beispielkonfiguration; False, wenn die Datei schon existiert."""
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(example_config(), encoding="utf-8")
    return True


_BARE_KEY = re.compile(r"^[A-Za-z0-9_-]+$")


def _toml_key(key: str) -> str:
    return key if _BARE_KEY.match(key) else json.dumps(key, ensure_ascii=False)


def _toml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def add_alias(cfg: Config, name: str, loc: Location, extra: dict | None = None) -> Path:
    """Hängt [aliases.NAME] mit den aufgelösten Koordinaten an die Benutzerkonfiguration an."""
    path = cfg.user_path
    existing, _ = cfg.find_alias(name)
    if existing is not None:
        raise WetterError(t("err.alias_exists", name=name, path=path))
    if not path.exists():
        init_config(path)
    lines = ["", f"[aliases.{_toml_key(name)}]", f"name = {_toml_str(loc.name)}",
             f"lat = {loc.lat:.5f}", f"lon = {loc.lon:.5f}"]
    if loc.country_code:
        lines.append(f"country = {_toml_str(loc.country_code)}")
    if loc.region:
        lines.append(f"region = {_toml_str(loc.region)}")
    if loc.postcode:
        lines.append(f"postcode = {_toml_str(loc.postcode)}")
    if loc.timezone:
        lines.append(f"timezone = {_toml_str(loc.timezone)}")
    for key, value in (extra or {}).items():
        if value is not None:
            lines.append(f"{_toml_key(key)} = {_toml_str(str(value))}")
    with path.open("a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


def alias_entry(cfg: Config, name: str):
    """(Location|None, Suchbegriff|None, Land, Overrides, Anzeigename) für einen Alias, sonst None."""
    alias, entry = cfg.find_alias(name)
    if alias is None:
        return None
    if isinstance(entry, str):
        entry = {"query": entry}
    if not isinstance(entry, dict):
        raise WetterError(t("err.alias_invalid", name=alias))
    overrides = {k: v for k, v in entry.items() if k in OVERRIDE_KEYS and k != "country"}
    country = entry.get("country")
    if "lat" in entry and "lon" in entry:
        try:
            lat, lon = float(entry["lat"]), float(entry["lon"])
        except (TypeError, ValueError):
            raise WetterError(t("err.alias_invalid", name=alias)) from None
        loc = Location(
            name=str(entry.get("name") or alias), lat=lat, lon=lon,
            country_code=str(country).upper() if country else None,
            region=entry.get("region"), timezone=entry.get("timezone"),
            postcode=entry.get("postcode"),
        )
        return loc, None, country, overrides, entry.get("name")
    if entry.get("query"):
        return None, str(entry["query"]), country, overrides, entry.get("name")
    raise WetterError(t("err.alias_invalid", name=alias))
