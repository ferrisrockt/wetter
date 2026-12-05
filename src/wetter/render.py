"""Textausgabe für das Terminal."""

from __future__ import annotations

import os
import re
import shutil
import sys
import textwrap
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from .conditions import icon
from .i18n import get_language, t, tl
from .model import Alert, Day, Forecast, Hour
from .units import Units, convert_precip, convert_temp, convert_wind, temp_label, wind_label

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

BOLD, DIM = "1", "2"
RED, GREEN, YELLOW, BLUE, MAGENTA, CYAN = "31", "32", "33", "34", "35", "36"
BRIGHT_RED, BRIGHT_YELLOW, BRIGHT_BLUE, BRIGHT_CYAN = "91", "93", "94", "96"


def use_color(setting: str, stream=None) -> bool:
    stream = stream or sys.stdout
    setting = "auto" if setting is None else str(setting).lower()
    if setting in ("always", "yes", "true"):
        return True
    if setting in ("never", "no", "false"):
        return False
    if os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb":
        return False
    return bool(getattr(stream, "isatty", lambda: False)())


def icon_mode(setting: str, stream=None) -> str:
    setting = "auto" if setting is None else str(setting).lower()
    if setting in ("emoji", "ascii", "none"):
        return setting
    stream = stream or sys.stdout
    encoding = (getattr(stream, "encoding", "") or "").lower()
    if "utf" not in encoding:
        return "ascii"
    if os.name == "nt" and not (os.environ.get("WT_SESSION") or os.environ.get("TERM_PROGRAM")):
        return "ascii"  # klassische Windows-Konsole kann keine Emoji darstellen
    return "emoji"


def vlen(text: str) -> int:
    return len(ANSI_RE.sub("", text))


@dataclass
class RenderOptions:
    units: Units
    color: bool = True
    icons: str = "emoji"
    days: int = 5
    hourly_days: int = 1
    hourly_step: int = 1
    now_only: bool = False
    verbose: bool = False
    width: int = 0


class Fmt:
    def __init__(self, opts: RenderOptions):
        self.opts = opts
        self.units = opts.units
        self.de = get_language() == "de"

    # -- Stil -------------------------------------------------------------
    def style(self, text: str, *codes: str) -> str:
        if not self.opts.color or not codes or not text:
            return text
        return "\x1b[" + ";".join(codes) + "m" + text + "\x1b[0m"

    # -- Zahlen ------------------------------------------------------------
    def num(self, value: float, digits: int = 0) -> str:
        text = f"{value:.{digits}f}"
        if text.startswith("-") and float(text) == 0:
            text = text[1:]
        return text.replace(".", ",") if self.de else text

    def temp(self, celsius, digits: int = 0, unit: bool = False, colored: bool = True) -> str:
        if celsius is None:
            return "–"
        value = convert_temp(celsius, self.units.temperature)
        text = self.num(value, digits) + (" " + temp_label(self.units.temperature) if unit else "°")
        if not colored:
            return text
        if celsius < -5:
            code = BRIGHT_BLUE
        elif celsius < 3:
            code = BRIGHT_CYAN
        elif celsius < 12:
            code = CYAN
        elif celsius < 20:
            code = GREEN
        elif celsius < 27:
            code = YELLOW
        elif celsius < 32:
            code = BRIGHT_RED
        else:
            code = RED
        return self.style(text, code)

    def wind(self, kmh, unit: bool = False) -> str:
        if kmh is None:
            return "–"
        value = convert_wind(kmh, self.units.wind)
        digits = 1 if self.units.wind == "m/s" else 0
        text = self.num(value, digits)
        if unit:
            text += " " + wind_label(self.units.wind)
        if kmh >= 89:
            return self.style(text, BOLD, RED)
        if kmh >= 62:
            return self.style(text, YELLOW)
        return text

    def precip(self, mm, unit: bool = False) -> str:
        if mm is None:
            return "–"
        value = convert_precip(mm, self.units.precipitation)
        digits = 2 if self.units.precipitation == "in" else 1
        text = self.num(value, digits) + (" " + self.units.precipitation if unit else "")
        return self.style(text, BRIGHT_BLUE) if mm >= 0.1 else self.style(text, DIM)

    def percent(self, value, colored_precip: bool = False) -> str:
        if value is None:
            return "–"
        text = f"{value:.0f} %"
        if colored_precip and value >= 50:
            return self.style(text, BRIGHT_BLUE)
        return text

    def uv(self, value, with_level: bool = False) -> str:
        if value is None:
            return "–"
        if value < 3:
            key, code = "uv.low", GREEN
        elif value < 6:
            key, code = "uv.moderate", YELLOW
        elif value < 8:
            key, code = "uv.high", BRIGHT_YELLOW
        elif value < 11:
            key, code = "uv.very_high", BRIGHT_RED
        else:
            key, code = "uv.extreme", MAGENTA
        text = self.num(value, 0)
        if with_level:
            text += f" ({t(key)})"
        return self.style(text, code)

    def direction(self, degrees) -> str:
        if degrees is None:
            return ""
        names = tl("compass")
        return names[int(((degrees % 360) + 22.5) // 45) % 8]

    def time(self, dt: datetime | None) -> str:
        return dt.strftime("%H:%M") if dt else "–"

    def day_label(self, d: date, today: date, long: bool = False) -> str:
        weekday = tl("weekdays")[d.weekday()]
        if self.de:
            stamp = f"{weekday} {d.day:02d}.{d.month:02d}."
        else:
            stamp = f"{weekday} {tl('months')[d.month - 1]} {d.day:02d}"
        if d == today:
            return f"{t('today')}, {stamp}" if long else t("today")
        if d == today + timedelta(days=1):
            return f"{t('tomorrow')}, {stamp}" if long else t("tomorrow")
        return stamp

    def condition(self, cond: str | None, is_day: bool | None = True) -> str:
        sym = icon(cond, is_day, self.opts.icons)
        name = t(f"cond.{cond}") if cond else ""
        return f"{sym} {name}".strip() if sym else name

    def coord(self, lat: float, lon: float) -> str:
        ns = t("north") if lat >= 0 else t("south")
        ew = t("east") if lon >= 0 else t("west")
        return f"{self.num(abs(lat), 2)}° {ns}  {self.num(abs(lon), 2)}° {ew}"


def table(headers: list[str], rows: list[list[str]], align: str, indent: str = "  ",
          fmt: Fmt | None = None) -> list[str]:
    """Einfache Tabelle; align: Zeichen je Spalte, 'l' oder 'r'. Letzte Spalte unbegrenzt."""
    widths = [vlen(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], vlen(cell))

    def line(cells: list[str]) -> str:
        out = []
        for i, cell in enumerate(cells):
            pad = widths[i] - vlen(cell)
            if i == len(cells) - 1:
                out.append(cell if align[i] == "l" else " " * pad + cell)
            elif align[i] == "r":
                out.append(" " * pad + cell)
            else:
                out.append(cell + " " * pad)
        return indent + "  ".join(out).rstrip()

    head = line(headers)
    lines = [fmt.style(head, DIM) if fmt else head]
    lines.extend(line(r) for r in rows)
    return lines


def _wrap(text: str, width: int, indent: str) -> list[str]:
    lines: list[str] = []
    for para in str(text).replace("\r", "").split("\n"):
        para = " ".join(para.split())
        if not para:
            continue
        lines.extend(textwrap.wrap(para, width=max(30, width - len(indent)),
                                   initial_indent=indent, subsequent_indent=indent))
    return lines


def _alert_lines(fc: Forecast, f: Fmt, width: int) -> list[str]:
    if fc.alerts_source is None:
        return [f.style(t("alerts.unavailable"), DIM)]
    if not fc.alerts:
        return [f.style("✓ " if f.opts.icons == "emoji" else "", GREEN)
                + f.style(t("alerts.none", source=fc.alerts_source), DIM)]
    sev_order = {"extreme": 4, "severe": 3, "moderate": 2, "minor": 1}
    alerts = sorted(fc.alerts, key=lambda a: (-sev_order.get(a.severity or "", 0),
                                              a.start or datetime.max))
    mark = "⚠️ " if f.opts.icons == "emoji" else "!! "
    lines = [f.style(mark + t("alerts.title", n=len(alerts)), BOLD, RED)]
    today = fc.now().date()
    for a in alerts:
        lines.extend(_one_alert(a, f, width, today))
    return lines


def _one_alert(a: Alert, f: Fmt, width: int, today: date) -> list[str]:
    color = {"extreme": (BOLD, MAGENTA), "severe": (BOLD, RED), "moderate": (BRIGHT_YELLOW,),
             "minor": (YELLOW,)}.get(a.severity or "", (YELLOW,))
    sev = t(f"sev.{a.severity}") if a.severity else t("sev.unknown")
    lines = ["  " + f.style("■ ", *color) + f.style(a.title, BOLD) + "  " + f.style(f"[{sev}]", *color)]
    span = []
    if a.start:
        span.append(f"{f.day_label(a.start.date(), today)} {f.time(a.start)}")
    if a.end:
        span.append(f"{f.day_label(a.end.date(), today)} {f.time(a.end)}")
    meta = " – ".join(span)
    if a.sender:
        meta = f"{meta}  ({a.sender})" if meta else a.sender
    if meta:
        lines.append("    " + f.style(meta, DIM))
    limit = None if f.opts.verbose else 3
    for label, text in ((None, a.description), (t("alerts.instruction"), a.instruction)):
        if not text:
            continue
        if label and not f.opts.verbose:
            continue
        body = _wrap(f"{label}: {text}" if label else text, width, "    ")
        if limit is not None and len(body) > limit:
            body = body[:limit] + ["    " + f.style(t("alerts.more"), DIM)]
        lines.extend(body)
    return lines


def _current_lines(fc: Forecast, f: Fmt) -> list[str]:
    cur = fc.current
    if cur is None:
        return []
    now = fc.now()
    today = next((d for d in fc.days if d.date == now.date()), None)
    when = cur.time or now
    head = f"{t('now')} · {f.day_label(when.date(), now.date(), long=True)} {f.time(when)}"
    cond = f.condition(cur.condition, cur.is_day)
    lines = [f.style(head, BOLD) + (f"   {cond}" if cond else "")]

    rows: list[tuple[str, str]] = []
    temp = f.temp(cur.temperature, 1, unit=True)
    if cur.feels_like is not None:
        temp += f"   {t('feels_like')} {f.temp(cur.feels_like, 1, unit=True)}"
    rows.append((t("temperature"), temp))
    wind = f.wind(cur.wind_speed, unit=True)
    if cur.wind_dir is not None and cur.wind_speed:
        wind += f" {t('from_dir')} {f.direction(cur.wind_dir)}"
    if cur.wind_gust is not None:
        wind += f" · {t('gusts')} {f.wind(cur.wind_gust, unit=True)}"
    rows.append((t("wind"), wind))
    precip = f.precip(cur.precipitation, unit=True)
    if today and today.precipitation is not None:
        precip += f"   ({t('today')} {f.precip(today.precipitation, unit=True)}"
        if today.precip_prob is not None:
            precip += f", {f.percent(today.precip_prob)}"
        precip += ")"
    rows.append((t("precipitation"), precip))
    rows.append((t("humidity"), f.percent(cur.humidity)))
    uv = f.uv(cur.uv, with_level=True)
    if today and today.uv_max is not None:
        uv += f"   {t('uv_max_today')} {f.uv(today.uv_max)}"
    rows.append((t("uv"), uv))
    if today:
        rows.append((t("sun"), _sun_text(today, f)))

    width = max(vlen(label) for label, _ in rows)
    for label, value in rows:
        lines.append("  " + label.ljust(width) + "  " + value)
    return lines


def _sun_text(d: Day, f: Fmt) -> str:
    if d.sun_note in ("polar_night", "midnight_sun"):
        return t(d.sun_note)
    if not d.sunrise and not d.sunset:
        return "–"
    text = f"↑ {f.time(d.sunrise)}   ↓ {f.time(d.sunset)}"
    if d.sunrise and d.sunset and d.sunset > d.sunrise:
        minutes = int((d.sunset - d.sunrise).total_seconds() // 60)
        text += "   " + f.style("(" + t("daylight", h=minutes // 60, m=minutes % 60) + ")", DIM)
    return text


def _select_hours(fc: Forecast, opts: RenderOptions) -> dict[date, list[Hour]]:
    now = fc.now()
    step = fc.hourly_step
    last_day = now.date() + timedelta(days=opts.hourly_days - 1)
    groups: dict[date, list[Hour]] = {}
    for h in fc.hours:
        if h.time + timedelta(hours=step) <= now:  # Zeitraum bereits vorbei
            continue
        if h.time.date() > last_day:
            continue
        if opts.hourly_step > step and h.time.hour % opts.hourly_step != 0:
            continue
        groups.setdefault(h.time.date(), []).append(h)
    return groups


def _hourly_lines(fc: Forecast, f: Fmt, opts: RenderOptions) -> list[str]:
    groups = _select_hours(fc, opts)
    if not groups:
        return []
    today = fc.now().date()
    u = f.units
    headers = [t("h.time"), f"{t('h.temp')} {temp_label(u.temperature)}", t("h.feels"),
               f"{t('h.precip')} {u.precipitation}", t("h.prob"),
               f"{t('h.wind')} {wind_label(u.wind)}", t("h.gust"), t("h.hum"), t("h.uv"),
               t("h.weather")]
    lines: list[str] = []
    for d in sorted(groups):
        if lines:
            lines.append("")
        lines.append(f.style(f"{t('hourly')} · {f.day_label(d, today, long=True)}", BOLD))
        rows = []
        for h in groups[d]:
            wind = f.wind(h.wind_speed)
            direction = f.direction(h.wind_dir)
            if direction:
                wind += f" {direction:<2}"
            rows.append([
                f.time(h.time), f.temp(h.temperature, 0), f.temp(h.feels_like, 0, colored=False),
                f.precip(h.precipitation), f.percent(h.precip_prob, True), wind,
                f.wind(h.wind_gust), f.percent(h.humidity), f.uv(h.uv),
                f.condition(h.condition, h.is_day),
            ])
        lines.extend(table(headers, rows, "lrrrrrrrrl", fmt=f))
    return lines


def _daily_lines(fc: Forecast, f: Fmt, opts: RenderOptions) -> list[str]:
    today = fc.now().date()
    days = [d for d in fc.days if d.date >= today][: max(opts.days, 0)]
    if not days:
        return []
    u = f.units
    headers = [t("h.day"), f"{t('h.min')} {temp_label(u.temperature)}", t("h.max"),
               f"{t('h.precip')} {u.precipitation}", t("h.prob"),
               f"{t('h.wind')} {wind_label(u.wind)}", t("h.gust"), t("h.hum"), t("h.uv"),
               t("h.sunrise"), t("h.sunset"), t("h.weather")]
    rows = []
    for d in days:
        wind = f.wind(d.wind_max)
        direction = f.direction(d.wind_dir)
        if direction:
            wind += f" {direction:<2}"
        if d.sun_note in ("polar_night", "midnight_sun"):
            rise, sset = t(d.sun_note), ""
        else:
            rise, sset = f.time(d.sunrise), f.time(d.sunset)
        rows.append([
            f.day_label(d.date, today), f.temp(d.temp_min, 0), f.temp(d.temp_max, 0),
            f.precip(d.precipitation), f.percent(d.precip_prob, True), wind,
            f.wind(d.wind_gust_max), f.percent(d.humidity), f.uv(d.uv_max),
            rise, sset, f.condition(d.condition, True),
        ])
    return [f.style(t("forecast"), BOLD)] + table(headers, rows, "lrrrrrrrrrrl", fmt=f)


def render(fc: Forecast, opts: RenderOptions) -> str:
    f = Fmt(opts)
    width = opts.width or shutil.get_terminal_size((100, 24)).columns
    loc = fc.location
    header = f.style(loc.label(), BOLD, BRIGHT_CYAN)
    header += "  " + f.style(f"{f.coord(loc.lat, loc.lon)} · {t('source')}: {fc.provider}", DIM)

    sections: list[list[str]] = [[header], _alert_lines(fc, f, width), _current_lines(fc, f)]
    if not opts.now_only:
        if opts.hourly_days > 0:
            sections.append(_hourly_lines(fc, f, opts))
        sections.append(_daily_lines(fc, f, opts))
    notes = list(dict.fromkeys(fc.notes))
    if notes:
        sections.append([f.style("ℹ " + n if opts.icons == "emoji" else "i " + n, DIM) for n in notes])

    out: list[str] = []
    for i, block in enumerate(s for s in sections if s):
        if i > 1:
            out.append("")
        out.extend(block)
    return "\n".join(out)
