"""Tests without network access: python -m unittest discover -s tests"""

import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wetter import config  # noqa: E402
from wetter.astro import sun_times  # noqa: E402
from wetter.conditions import dominant, from_owm, from_weatherapi, from_wmo, from_wwo  # noqa: E402
from wetter.enrich import apparent_temperature, days_from_hours, enrich  # noqa: E402
from wetter.geocode import parse_coords, parse_postcode, split_country  # noqa: E402
from wetter.i18n import set_language  # noqa: E402
from wetter.model import Forecast, Hour, Location  # noqa: E402
from wetter.units import convert_wind, resolve_units  # noqa: E402
from wetter.util import clock_on, utc_now  # noqa: E402


class TestGeocodeParsing(unittest.TestCase):
    def test_postcodes(self):
        self.assertEqual(parse_postcode("10115"), ("10115", None))
        self.assertEqual(parse_postcode("DE-10115"), ("10115", "DE"))
        self.assertEqual(parse_postcode("at 1010"), ("1010", "AT"))
        self.assertEqual(parse_postcode("8010, at"), ("8010", "AT"))
        self.assertEqual(parse_postcode("SW1A 1AA"), ("SW1A 1AA", None))
        self.assertIsNone(parse_postcode("Berlin"))
        self.assertIsNone(parse_postcode("Frankfurt am Main"))

    def test_coords(self):
        self.assertEqual(parse_coords("52.52,13.41"), (52.52, 13.41))
        self.assertEqual(parse_coords("-33.9 18.4"), (-33.9, 18.4))
        self.assertIsNone(parse_coords("10115"))

    def test_country_suffix(self):
        self.assertEqual(split_country("Paris, FR"), ("Paris", "FR"))
        self.assertEqual(split_country("Halle (Saale)"), ("Halle (Saale)", None))


class TestUnits(unittest.TestCase):
    def test_presets(self):
        u = resolve_units("metric", None)
        self.assertEqual((u.temperature, u.wind, u.precipitation), ("C", "km/h", "mm"))
        u = resolve_units("auto", "US")
        self.assertEqual((u.temperature, u.wind, u.precipitation), ("F", "mph", "in"))
        u = resolve_units("metric", None, wind="m/s")
        self.assertEqual(u.wind, "m/s")

    def test_wind(self):
        self.assertAlmostEqual(convert_wind(36, "m/s"), 10.0)
        self.assertEqual(convert_wind(0.5, "bft"), 0.0)
        self.assertEqual(convert_wind(100, "bft"), 10.0)
        self.assertEqual(convert_wind(150, "bft"), 12.0)


class TestConditions(unittest.TestCase):
    def test_maps(self):
        self.assertEqual(from_wmo(0), "clear")
        self.assertEqual(from_wmo(95), "thunderstorm")
        self.assertEqual(from_owm(804), "cloudy")
        self.assertEqual(from_owm(502), "heavy_rain")
        self.assertEqual(from_wwo("113"), "clear")
        self.assertEqual(from_weatherapi(1195), "heavy_rain")

    def test_dominant(self):
        self.assertEqual(dominant(["clear"] * 10 + ["rain"] * 3), "rain")
        self.assertEqual(dominant(["clear"] * 12 + ["drizzle"]), "clear")
        self.assertIsNone(dominant([None, None]))


class TestAstro(unittest.TestCase):
    def test_berlin_midsummer(self):
        rise, sset, note = sun_times(date(2026, 6, 21), 52.52, 13.405, 7200)
        self.assertIsNone(note)
        self.assertLess(abs((rise - datetime(2026, 6, 21, 4, 43)).total_seconds()), 300)
        self.assertLess(abs((sset - datetime(2026, 6, 21, 21, 34)).total_seconds()), 300)

    def test_polar(self):
        self.assertEqual(sun_times(date(2026, 12, 21), 78.2, 15.6, 3600)[2], "polar_night")
        self.assertEqual(sun_times(date(2026, 6, 21), 78.2, 15.6, 7200)[2], "midnight_sun")


class TestUtil(unittest.TestCase):
    def test_clock(self):
        d = date(2026, 12, 5)
        self.assertEqual(clock_on(d, "08:03 AM"), datetime(2026, 12, 5, 8, 3))
        self.assertEqual(clock_on(d, "12:10 AM"), datetime(2026, 12, 5, 0, 10))
        self.assertEqual(clock_on(d, "03:55 PM"), datetime(2026, 12, 5, 15, 55))
        self.assertIsNone(clock_on(d, "No sunrise"))

    def test_apparent(self):
        self.assertLess(apparent_temperature(0, 30, 80), -5)
        self.assertGreater(apparent_temperature(32, 5, 70), 35)
        self.assertEqual(apparent_temperature(15, 10, 50), 15)


class TestEnrich(unittest.TestCase):
    def test_days_from_hours(self):
        start = datetime(2026, 12, 5, 0, 0)
        hours = [Hour(time=start + timedelta(hours=i), temperature=float(i % 24),
                      precipitation=0.5, humidity=80, wind_speed=float(i % 24),
                      condition="cloudy") for i in range(48)]
        days = days_from_hours(hours)
        self.assertEqual(len(days), 2)
        self.assertEqual(days[0].temp_min, 0.0)
        self.assertEqual(days[0].temp_max, 23.0)
        self.assertAlmostEqual(days[0].precipitation, 12.0)
        self.assertEqual(days[0].wind_max, 23.0)

    def test_enrich_fills(self):
        loc = Location("Berlin", 52.52, 13.405, "DE", timezone="Europe/Berlin")
        start = (utc_now() + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0) - timedelta(hours=2)
        hours = [Hour(time=start + timedelta(hours=i), temperature=5.0, wind_speed=20.0,
                      humidity=80, condition="rain") for i in range(30)]
        fc = enrich(Forecast(location=loc, provider="test", hours=hours, utc_offset=3600))
        self.assertTrue(fc.days)
        self.assertIsNotNone(fc.days[0].sunrise)
        self.assertIsNotNone(fc.current)
        self.assertLess(fc.current.feels_like, 5.0)


class TestDryDayCondition(unittest.TestCase):
    def test_precip_code_without_amount(self):
        from wetter.model import Day
        loc = Location("Frankfurt", 50.11, 8.68, "DE", timezone="Europe/Berlin")
        day = date(2026, 12, 5)
        hours = [Hour(time=datetime(2026, 12, 5, h), temperature=3.0, precipitation=0.0,
                      condition="partly_cloudy") for h in range(24)]
        fc = Forecast(location=loc, provider="test", hours=hours, utc_offset=3600,
                      days=[Day(date=day, precipitation=0.0, condition="drizzle")])
        enrich(fc)
        self.assertEqual(fc.days[0].condition, "partly_cloudy")


class TestConfig(unittest.TestCase):
    def setUp(self):
        set_language("de")

    def test_example_config_parses(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text(config.example_config(), encoding="utf-8")
            cfg = config.load(str(path))
            self.assertEqual(cfg.general["provider"], "open-meteo")

    def test_alias_and_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text(
                '[general]\nprovider = "open-meteo"\ndays = 3\n'
                '[aliases]\nhome = "10115"\n'
                'berg = { lat = 47.42, lon = 10.98, name = "Zugspitze", provider = "wttr" }\n'
                '[countries.us]\nunits = "imperial"\n',
                encoding="utf-8",
            )
            cfg = config.load(str(path))
            loc, query, country, over, name = config.alias_entry(cfg, "HOME")
            self.assertIsNone(loc)
            self.assertEqual(query, "10115")
            loc, query, country, over, name = config.alias_entry(cfg, "berg")
            self.assertEqual(loc.name, "Zugspitze")
            self.assertEqual(over, {"provider": "wttr"})
            s = config.effective(cfg, "US", over, {"days": None})
            self.assertEqual((s["provider"], s["units"], s["days"]), ("wttr", "imperial", 3))
            self.assertIsNone(config.alias_entry(cfg, "unbekannt"))

    def test_add_alias_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text(config.example_config(), encoding="utf-8")
            cfg = config.load(str(path))
            config.add_alias(cfg, "oma", Location("Graz", 47.07, 15.44, "AT", "Steiermark"))
            cfg = config.load(str(path))
            loc = config.alias_entry(cfg, "oma")[0]
            self.assertEqual((loc.name, loc.country_code), ("Graz", "AT"))


class TestRemoveAlias(unittest.TestCase):
    CONFIG = (
        '# my config\n'
        '[general]\n'
        'provider = "open-meteo"\n'
        '\n'
        '[aliases]\n'
        '# favourite places\n'
        'home = "10115"\n'
        '"my place" = { query = "8010", country = "AT" }\n'
        'work = "München"\n'
        '\n'
        '[aliases.berg]\n'
        'name = "Zugspitze"\n'
        'lat = 47.42\n'
        'lon = 10.98\n'
        '\n'
        '# per country\n'
        '[countries.US]\n'
        'units = "imperial"\n'
    )

    def setUp(self):
        set_language("en")
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "config.toml"
        self.path.write_text(self.CONFIG, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()
        set_language("de")

    def _remove(self, name):
        cfg = config.load(str(self.path))
        config.remove_alias(cfg, name)
        return config.load(str(self.path)), self.path.read_text(encoding="utf-8")

    def test_remove_line_alias(self):
        cfg, text = self._remove("HOME")
        self.assertEqual(set(cfg.aliases), {"my place", "work", "berg"})
        self.assertIn("# favourite places", text)
        self.assertIn('work = "München"', text)

    def test_remove_quoted_inline_table(self):
        cfg, _ = self._remove("my place")
        self.assertEqual(set(cfg.aliases), {"home", "work", "berg"})

    def test_remove_table_alias_keeps_following_sections(self):
        cfg, text = self._remove("berg")
        self.assertEqual(set(cfg.aliases), {"home", "my place", "work"})
        self.assertNotIn("Zugspitze", text)
        self.assertIn("# per country", text)
        self.assertEqual(cfg.countries["US"]["units"], "imperial")

    def test_remove_added_alias(self):
        cfg = config.load(str(self.path))
        config.add_alias(cfg, "oma", Location("Graz", 47.07, 15.44, "AT"))
        cfg, _ = self._remove("oma")
        self.assertNotIn("oma", cfg.aliases)

    def test_unknown_alias(self):
        cfg = config.load(str(self.path))
        with self.assertRaises(config.WetterError):
            config.remove_alias(cfg, "nowhere")
        self.assertEqual(self.path.read_text(encoding="utf-8"), self.CONFIG)


if __name__ == "__main__":
    unittest.main()
