"""HTTP-Zugriff (nur Standardbibliothek). Proxy-Variablen wie HTTPS_PROXY werden beachtet."""

from __future__ import annotations

import json
import socket
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from . import __version__
from .errors import HttpError, WetterError
from .i18n import t

USER_AGENT = f"wetter-cli/{__version__} (command line weather tool; Python urllib)"


def _redact(text: str, secrets) -> str:
    for secret in secrets or ():
        if secret:
            text = text.replace(str(secret), "***")
    return text


def _host(url: str) -> str:
    try:
        return urlsplit(url).netloc or url
    except ValueError:
        return url


def build_url(url: str, params: dict | None = None) -> str:
    if not params:
        return url
    clean = {k: v for k, v in params.items() if v is not None}
    return url + ("&" if "?" in url else "?") + urlencode(clean, safe=",:")


def get_json(url: str, params: dict | None = None, timeout: float = 15.0,
             secrets=(), headers: dict | None = None):
    full = build_url(url, params)
    shown = _redact(full, secrets)
    hdrs = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    request = Request(full, headers=hdrs)
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except HTTPError as exc:
        try:
            body = exc.read(500).decode("utf-8", "replace")
        except Exception:
            body = ""
        raise HttpError(exc.code, _redact(shown.split("?")[0], secrets), _redact(body, secrets)) from None
    except (URLError, socket.timeout, TimeoutError, OSError) as exc:
        reason = getattr(exc, "reason", None) or exc
        raise WetterError(t("err.network", url=_host(shown), reason=_redact(str(reason), secrets))) from None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise WetterError(t("err.badjson", url=_host(shown))) from None
