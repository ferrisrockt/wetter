from __future__ import annotations

from .i18n import t


class WetterError(Exception):
    """Error shown to the user as a plain message."""


class HttpError(WetterError):
    def __init__(self, status: int, url: str, body: str = ""):
        self.status = status
        self.url = url
        self.body = body
        msg = t("err.http", status=status, url=url)
        snippet = " ".join(body.split())[:200]
        if snippet:
            msg += f" – {snippet}"
        super().__init__(msg)
