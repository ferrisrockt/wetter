from __future__ import annotations

import os

from ..errors import HttpError, WetterError
from ..i18n import t
from ..model import Alert, Forecast, Location
from ..net import get_json


class Provider:
    name = ""
    title = ""
    homepage = ""
    max_days = 7
    step = 1                 # Raster der Stundenwerte in Stunden
    has_uv = True
    alerts_mode = "no"       # "yes" | "no" | Schlüssel für Hinweis (z. B. "alerts.onecall")
    needs_key = False
    key_env: tuple[str, ...] = ()
    coverage = "cov.world"

    def __init__(self, settings: dict | None = None, lang: str = "de", timeout: float = 15):
        self.settings = settings or {}
        self.lang = lang
        self.timeout = timeout

    # Liefert dieser Dienst (mit den aktuellen Einstellungen) Warnungen?
    @property
    def has_alerts(self) -> bool:
        return self.alerts_mode == "yes"

    def api_key(self, required: bool = True) -> str | None:
        key = str(self.settings.get("api_key") or "").strip()
        if not key:
            for env in self.key_env:
                key = os.environ.get(env, "").strip()
                if key:
                    break
        if not key and required:
            raise WetterError(t("err.key_missing", provider=self.title, name=self.name,
                                env=" / ".join(self.key_env) or "-"))
        return key or None

    def get(self, url: str, params: dict | None = None, secrets=()):
        try:
            return get_json(url, params, timeout=self.timeout, secrets=secrets)
        except HttpError as exc:
            if exc.status in (401, 403) and self.needs_key:
                raise WetterError(t("err.key_invalid", provider=self.title, name=self.name,
                                    status=exc.status)) from None
            raise

    def forecast(self, loc: Location, days: int) -> Forecast:
        raise NotImplementedError

    def alerts(self, loc: Location, utc_offset: int | None = None) -> list[Alert]:
        raise WetterError(t("err.alerts_provider", provider=self.title))


def series(block: dict, name: str, length: int) -> list:
    """Spalte aus einem spaltenorientierten Block (Open-Meteo), sonst Liste aus None."""
    values = block.get(name) if isinstance(block, dict) else None
    if not isinstance(values, list) or len(values) != length:
        return [None] * length
    return values


def normalize_severity(value) -> str | None:
    v = str(value or "").strip().lower()
    if v in ("minor", "moderate", "severe", "extreme"):
        return v
    return None
