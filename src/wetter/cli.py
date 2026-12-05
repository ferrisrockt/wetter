"""Command line: wetter [LOCATION ...] [options]"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__, config
from .enrich import enrich
from .errors import WetterError
from .geocode import Geocoder
from .i18n import resolve_language, set_language, t
from .model import Forecast, Location
from .paths import cache_dir
from .providers import PROVIDERS, get_provider
from .render import Fmt, RenderOptions, icon_mode, render, table, use_color
from .units import PRECIP_UNITS, WIND_UNITS, resolve_units

# rough bounding box of Germany, used when coordinates come without a country
_DE_BBOX = (47.2, 55.1, 5.8, 15.1)


def setup_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError, OSError):
            pass
    if os.name == "nt":  # enable ANSI colours in the Windows console
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            for handle_id in (-11, -12):
                handle = kernel32.GetStdHandle(handle_id)
                mode = ctypes.c_uint32()
                if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                    kernel32.SetConsoleMode(handle, mode.value | 0x0004)
        except Exception:
            pass


def build_parser(user_config_path) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wetter",
        description=t("help.description"),
        epilog=t("help.epilog", path=user_config_path),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("locations", nargs="*", metavar="LOCATION", help=t("help.locations"))
    parser.add_argument("-p", "--provider", help=t("help.provider", names=", ".join(PROVIDERS)))
    parser.add_argument("-d", "--days", type=int, help=t("help.days"))
    parser.add_argument("-H", "--hourly", type=int, dest="hourly_days", metavar="DAYS",
                        help=t("help.hourly"))
    parser.add_argument("-s", "--step", type=int, dest="hourly_step", metavar="HOURS",
                        help=t("help.step"))
    parser.add_argument("-n", "--now", action="store_true", help=t("help.now"))
    parser.add_argument("-c", "--country", metavar="CC", help=t("help.country"))
    parser.add_argument("--alerts", metavar="SOURCE", help=t("help.alerts"))
    parser.add_argument("--no-alerts", action="store_true", help=t("help.no_alerts"))

    units = parser.add_argument_group(t("group.units"))
    units.add_argument("-u", "--units", choices=("metric", "imperial", "uk", "si", "auto"),
                       help=t("help.units"))
    units.add_argument("--temp-unit", choices=("C", "F", "c", "f"), help=t("help.temp_unit"))
    units.add_argument("--wind-unit", choices=WIND_UNITS, help=t("help.wind_unit"))
    units.add_argument("--precip-unit", choices=PRECIP_UNITS, help=t("help.precip_unit"))
    units.add_argument("-l", "--lang", choices=("auto", "de", "en"), help=t("help.lang"))

    out = parser.add_argument_group(t("group.output"))
    out.add_argument("-j", "--json", action="store_true", help=t("help.json"))
    out.add_argument("--color", choices=("auto", "always", "never"), help=t("help.color"))
    out.add_argument("--no-color", action="store_true", help=t("help.no_color"))
    out.add_argument("--icons", choices=("auto", "emoji", "ascii", "none"), help=t("help.icons"))
    out.add_argument("-v", "--verbose", action="store_true", help=t("help.verbose"))

    admin = parser.add_argument_group(t("group.admin"))
    admin.add_argument("--config", metavar="FILE", help=t("help.config"))
    admin.add_argument("--init-config", action="store_true", help=t("help.init_config"))
    admin.add_argument("--config-path", action="store_true", help=t("help.config_path"))
    admin.add_argument("--list-providers", action="store_true", help=t("help.list_providers"))
    admin.add_argument("--list-aliases", action="store_true", help=t("help.list_aliases"))
    admin.add_argument("--add-alias", metavar="NAME", help=t("help.add_alias"))
    admin.add_argument("--remove-alias", metavar="NAME", help=t("help.remove_alias"))
    admin.add_argument("--search", action="store_true", help=t("help.search"))
    admin.add_argument("-V", "--version", action="version", version=f"wetter {__version__}",
                       help=t("help.version"))
    return parser


def cli_overrides(args) -> dict:
    over = {
        "provider": args.provider,
        "days": args.days,
        "hourly_days": args.hourly_days,
        "hourly_step": args.hourly_step,
        "language": args.lang,
        "icons": args.icons,
        "color": "never" if args.no_color else args.color,
        "alerts": "none" if args.no_alerts else args.alerts,
    }
    if args.now:
        over["hourly_days"] = 0
    return over


def _in_germany(loc: Location) -> bool:
    if loc.country_code:
        return loc.country_code.upper() == "DE"
    lat_min, lat_max, lon_min, lon_max = _DE_BBOX
    return lat_min <= loc.lat <= lat_max and lon_min <= loc.lon <= lon_max


def resolve_location(query: str, cfg: config.Config, geocoder: Geocoder, args):
    entry = config.alias_entry(cfg, query)
    if entry is None:
        return geocoder.resolve(query, args.country), {}
    loc, search, country, overrides, display_name = entry
    if loc is None:
        loc = geocoder.resolve(search, country or args.country)
        if display_name:
            loc.name = str(display_name)
    return loc, overrides


def fetch(loc: Location, settings: dict, cfg: config.Config, lang: str) -> Forecast:
    timeout = settings["timeout"]
    provider_cls = get_provider(settings["provider"])
    provider = provider_cls(cfg.provider_settings(provider_cls.name), lang, timeout)
    wanted = max(1, settings["days"], settings["hourly_days"])
    fc = provider.forecast(loc, min(wanted, provider.max_days))
    if wanted > provider.max_days:
        fc.notes.append(t("note.days_limited", provider=provider.title, n=provider.max_days))

    source = str(settings.get("alerts") or "auto").strip().lower()
    alerts_provider = None
    if source in ("none", "off", "false", "no"):
        fc.alerts, fc.alerts_source = [], None
    elif source == "auto":
        if fc.alerts_source is None:  # otherwise the warnings already came with the forecast
            if provider.has_alerts:
                alerts_provider = provider
            elif _in_germany(loc):
                alerts_provider = get_provider("brightsky")(cfg.provider_settings("brightsky"),
                                                            lang, timeout)
    else:
        cls = get_provider(source)
        if cls.name == provider.name:
            if fc.alerts_source is None:
                alerts_provider = provider
        else:
            fc.alerts, fc.alerts_source = [], None
            alerts_provider = cls(cfg.provider_settings(cls.name), lang, timeout)

    if alerts_provider is not None:
        if not alerts_provider.has_alerts:
            fc.notes.append(t("note.alerts_no_support", provider=alerts_provider.title))
        else:
            try:
                fc.alerts = alerts_provider.alerts(loc, fc.utc_offset)
                fc.alerts_source = alerts_provider.title
            except WetterError as exc:
                fc.alerts, fc.alerts_source = [], None
                fc.notes.append(t("note.alerts_failed", msg=exc))
    return enrich(fc)


def print_providers(cfg: config.Config, current: str) -> None:
    headers = ["", t("providers.key"), t("providers.days"), t("providers.step"), "UV",
               t("providers.alerts"), t("providers.coverage"), "URL"]
    rows = []
    for name, cls in PROVIDERS.items():
        inst = cls(cfg.provider_settings(name))
        key = t("yes") if cls.needs_key else (t("optional") if name == "open-meteo" else t("no"))
        if inst.alerts_mode == "yes" or (name == "openweathermap" and inst.has_alerts):
            alerts = t("yes")
        elif inst.alerts_mode == "no":
            alerts = t("no")
        else:
            alerts = t(inst.alerts_mode)
        label = name + (" *" if name == current else "")
        rows.append([label, key, str(inst.max_days), f"{inst.step} h",
                     t("yes") if inst.has_uv else t("no"), alerts, t(cls.coverage), cls.homepage])
    print(t("providers.title") + "   (* = " + t("default_marker").strip("()") + ")")
    for line in table(headers, rows, "llrrllll"):
        print(line)


def print_aliases(cfg: config.Config) -> None:
    if not cfg.aliases:
        print(t("no_aliases"))
        return
    width = max(len(name) for name in cfg.aliases)
    for name, entry in cfg.aliases.items():
        if isinstance(entry, dict):
            if "lat" in entry and "lon" in entry:
                desc = f"{entry.get('name', name)} ({entry['lat']}, {entry['lon']})"
            else:
                desc = str(entry.get("query", "?"))
            if entry.get("country"):
                desc += f" [{entry['country']}]"
            extra = {k: v for k, v in entry.items() if k in config.OVERRIDE_KEYS and k != "country"}
            if extra:
                desc += "  " + ", ".join(f"{k}={v}" for k, v in extra.items())
        else:
            desc = str(entry)
        print(f"{name.ljust(width)}  {desc}")


def run(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    pre = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    pre.add_argument("--config")
    pre.add_argument("-l", "--lang")
    pre_args, _ = pre.parse_known_args(argv)

    # determine the language early so configuration errors are translated too
    set_language(resolve_language(pre_args.lang))
    cfg = config.load(pre_args.config)
    set_language(resolve_language(pre_args.lang or cfg.general.get("language")))

    args = build_parser(cfg.user_path).parse_args(argv)
    cli = cli_overrides(args)
    base = config.effective(cfg, None, {}, cli)
    base_lang = resolve_language(base["language"])
    set_language(base_lang)

    if args.config_path:
        print(cfg.user_path)
        return 0
    if args.init_config:
        if config.init_config(cfg.user_path):
            print(t("config_written", path=cfg.user_path))
            return 0
        print(t("config_exists", path=cfg.user_path), file=sys.stderr)
        return 1
    if args.list_providers:
        print_providers(cfg, get_provider(base["provider"]).name)
        return 0
    if args.remove_alias:
        path = config.remove_alias(cfg, args.remove_alias)
        print(t("alias_removed", name=args.remove_alias, path=path))
        return 0
    if args.list_aliases:
        print_aliases(cfg)
        return 0

    geocoder = Geocoder(
        mode=base["geocoder"], lang=base_lang, default_country=base["country"],
        timeout=base["timeout"], cache_dir=cache_dir() if base["cache"] else None,
    )

    if args.search:
        if not args.locations:
            raise WetterError(t("err.search_needs_location"))
        query = " ".join(args.locations)
        results = geocoder.search(query, args.country, limit=10)
        if not results:
            print(t("search.none", query=query))
            return 1
        f = Fmt(RenderOptions(units=resolve_units("metric", None), color=False))
        rows = [[str(i + 1), r.label(), f.coord(r.lat, r.lon), r.timezone or ""]
                for i, r in enumerate(results)]
        for line in table(["#", "", "", ""], rows, "rlll", indent=""):
            if line.strip():
                print(line)
        return 0

    if args.add_alias:
        if not args.locations:
            raise WetterError(t("err.alias_needs_location"))
        loc = geocoder.resolve(" ".join(args.locations), args.country)
        extra = {"provider": args.provider} if args.provider else {}
        path = config.add_alias(cfg, args.add_alias, loc, extra)
        print(t("alias_added", name=args.add_alias, label=loc.label(), path=path))
        return 0

    queries = args.locations or ([str(base["default_location"])] if base.get("default_location") else [])
    if not queries:
        raise WetterError(t("err.no_location", path=cfg.user_path))

    exit_code = 0
    json_out = []
    printed = False
    for query in queries:
        try:
            loc, alias_over = resolve_location(query, cfg, geocoder, args)
            settings = config.effective(cfg, loc.country_code, alias_over, cli)
            lang = resolve_language(settings["language"])
            set_language(lang)
            if args.units:
                units = resolve_units(args.units, loc.country_code, args.temp_unit,
                                      args.wind_unit, args.precip_unit)
            else:
                units = resolve_units(settings["units"], loc.country_code,
                                      args.temp_unit or settings.get("temperature"),
                                      args.wind_unit or settings.get("wind"),
                                      args.precip_unit or settings.get("precipitation"))
            fc = fetch(loc, settings, cfg, lang)
            if args.json:
                json_out.append(fc.to_dict())
                continue
            opts = RenderOptions(
                units=units,
                color=use_color(settings["color"]),
                icons=icon_mode(settings["icons"]),
                days=settings["days"],
                hourly_days=settings["hourly_days"],
                hourly_step=settings["hourly_step"],
                now_only=args.now,
                verbose=args.verbose,
            )
            if printed:
                print()
            print(render(fc, opts))
            printed = True
        except WetterError as exc:
            exit_code = 1
            print(f"{t('error')}: " + t("err.location_failed", query=query, msg=exc), file=sys.stderr)
        set_language(base_lang)

    if args.json:
        payload = json_out[0] if len(json_out) == 1 and len(queries) == 1 else json_out
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
    return exit_code


def main(argv=None) -> int:
    setup_console()
    try:
        return run(argv)
    except WetterError as exc:
        print(f"{t('error')}: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        return 0
