"""Locations of configuration and cache files (Linux/XDG and Windows)."""

from __future__ import annotations

import os
from pathlib import Path

APP = "wetter"


def _home() -> Path:
    return Path(os.path.expanduser("~"))


def config_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(_home() / "AppData" / "Roaming")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or str(_home() / ".config")
    return Path(base) / APP


def user_config_path() -> Path:
    env = os.environ.get("WETTER_CONFIG")
    if env:
        return Path(env).expanduser()
    return config_dir() / "config.toml"


def system_config_path() -> Path | None:
    if os.name == "nt":
        base = os.environ.get("PROGRAMDATA")
        return Path(base) / APP / "config.toml" if base else None
    return Path("/etc") / APP / "config.toml"


def cache_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(_home() / "AppData" / "Local")
        return Path(base) / APP / "cache"
    base = os.environ.get("XDG_CACHE_HOME") or str(_home() / ".cache")
    return Path(base) / APP
