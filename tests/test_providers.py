"""Parser tests with small sample responses (based on the providers' documentation)."""

import sys
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from wetter.enrich import enrich  # noqa: E402
from wetter.i18n import set_language  # noqa: E402
from wetter.model import Location  # noqa: E402
from wetter.providers import brightsky, openmeteo, openweathermap, weatherapi, wttr  # noqa: E402
from wetter.render import RenderOptions, render  # noqa: E402
from wetter.units import resolve_units  # noqa: E402
from wetter.util import utc_now  # noqa: E402

LOC = Location("Berlin", 52.52, 13.41, "DE", "Berlin", "Deutschland", "Europe/Berlin")
TODAY = (utc_now() + timedelta(hours=1)).date()


def _loc():
    return Location(**LOC.to_dict())


def openmeteo_sample():
    hours = [datetime(TODAY.year, TODAY.month, TODAY.day) + timedelta(hours=i) for i in range(48)]
    n = len(hours)
    return {
        "utc_offset_seconds": 3600,
        "timezone": "Europe/Berlin",
        "current": {"time": hours[10].strftime("%Y-%m-%dT%H:%M"), "temperature_2m": 4.2,
                    "apparent_temperature": 1.0, "relative_humidity_2m": 85, "precipitation": 0.2,
                    "weather_code": 61, "wind_speed_10m": 18.0, "wind_direction_10m": 225,
                    "wind_gusts_10m": 40.0, "is_day": 1},
        "hourly": {
            "time": [h.strftime("%Y-%m-%dT%H:%M") for h in hours],
            "temperature_2m": [3.0 + i % 5 for i in range(n)],
            "apparent_temperature": [0.0] * n,
            "relative_humidity_2m": [80] * n,
            "precipitation": [0.1] * n,
            "precipitation_probability": [40] * n,
            "weather_code": [3] * n,
            "wind_speed_10m": [15.0] * n,
            "wind_direction_10m": [200] * n,
            "wind_gusts_10m": [30.0] * n,
            "uv_index": [0.5] * n,
            "is_day": [1 if 8 <= h.hour < 16 else 0 for h in hours],
        },
        "daily": {
            "time": [TODAY.isoformat(), (TODAY + timedelta(days=1)).isoformat()],
            "weather_code": [61, 3],
            "temperature_2m_max": [7.0, 6.0],
            "temperature_2m_min": [1.0, 0.5],
            "precipitation_sum": [2.4, 0.0],
            "precipitation_probability_max": [80, 10],
            "wind_speed_10m_max": [25.0, 12.0],
            "wind_gusts_10m_max": [55.0, 20.0],
            "wind_direction_10m_dominant": [230, 180],
            "sunrise": [f"{TODAY.isoformat()}T08:03", f"{(TODAY + timedelta(days=1)).isoformat()}T08:04"],
            "sunset": [f"{TODAY.isoformat()}T15:55", f"{(TODAY + timedelta(days=1)).isoformat()}T15:55"],
            "uv_index_max": [0.8, 1.1],
        },
    }


class TestOpenMeteo(unittest.TestCase):
    def test_parse_and_render(self):
        set_language("de")
        fc = enrich(openmeteo.parse(openmeteo_sample(), _loc()))
        self.assertEqual(fc.current.condition, "rain")
        self.assertEqual(len(fc.hours), 48)
        self.assertEqual(fc.days[0].sunrise.hour, 8)
        self.assertEqual(fc.days[0].humidity, 80)
        fc.alerts_source = "Test"
        for units in ("metric", "imperial", "si"):
            text = render(fc, RenderOptions(units=resolve_units(units, None), color=False,
                                            icons="ascii", hourly_days=2, width=100))
            self.assertIn("Berlin", text)
            self.assertIn("Vorhersage", text)
        set_language("en")
        text = render(fc, RenderOptions(units=resolve_units("metric", None), color=True,
                                        icons="emoji", width=100))
        self.assertIn("Forecast", text)
        set_language("de")


class TestBrightSky(unittest.TestCase):
    def test_parse(self):
        recs = []
        for i in range(30):
            stamp = datetime(TODAY.year, TODAY.month, TODAY.day) + timedelta(hours=i)
            recs.append({"timestamp": stamp.strftime("%Y-%m-%dT%H:%M:%S+01:00"),
                         "temperature": 2.0 + i % 3, "precipitation": 0.0 if i % 2 else 1.0,
                         "precipitation_probability": 50, "wind_speed": 20.0,
                         "wind_direction": 250, "wind_gust_speed": 45.0,
                         "relative_humidity": 90, "condition": "rain",
                         "icon": "rain" if i % 2 == 0 else "cloudy"})
        hours, offset = brightsky.parse_weather({"weather": recs}, _loc())
        self.assertEqual(offset, 3600)
        self.assertEqual(len(hours), 30)
        alerts = brightsky.parse_alerts({"alerts": [{
            "headline_de": "Amtliche WARNUNG vor STURMBÖEN", "headline_en": "Official WARNING of GALE-FORCE GUSTS",
            "severity": "Moderate", "onset": f"{TODAY.isoformat()}T14:00:00+01:00",
            "expires": f"{TODAY.isoformat()}T22:00:00+01:00", "description_de": "Es treten Sturmböen auf.",
        }]}, "de", 3600)
        self.assertEqual(alerts[0].severity, "moderate")
        self.assertEqual(alerts[0].start.hour, 14)
        from wetter.model import Forecast
        fc = enrich(Forecast(location=_loc(), provider="Bright Sky", hours=hours, alerts=alerts,
                             alerts_source="Bright Sky", utc_offset=offset))
        self.assertIsNotNone(fc.days[0].sunrise)  # calculated
        text = render(fc, RenderOptions(units=resolve_units("metric", None), color=False, icons="none"))
        self.assertIn("STURMBÖEN", text)


class TestOpenWeatherMap(unittest.TestCase):
    def test_free(self):
        base = int((datetime(TODAY.year, TODAY.month, TODAY.day) - datetime(1970, 1, 1)).total_seconds()) - 3600
        cur = {"dt": base + 10 * 3600, "timezone": 3600,
               "main": {"temp": 5.0, "feels_like": 2.0, "humidity": 70},
               "wind": {"speed": 5.0, "deg": 270, "gust": 10.0},
               "weather": [{"id": 500, "description": "Leichter Regen", "icon": "10d"}],
               "rain": {"1h": 0.4}, "sys": {"sunrise": base + 8 * 3600, "sunset": base + 16 * 3600}}
        lst = [{"dt": base + i * 3 * 3600, "main": {"temp": 4.0, "feels_like": 1.0, "humidity": 75},
                "wind": {"speed": 4.0, "deg": 260}, "weather": [{"id": 803, "icon": "04d"}],
                "pop": 0.3} for i in range(16)]
        fc = openweathermap.parse_free(cur, {"list": lst, "city": {"timezone": 3600}}, _loc())
        self.assertAlmostEqual(fc.current.wind_speed, 18.0)
        self.assertEqual(fc.current.condition, "rain")
        self.assertEqual(fc.days[0].sunrise.hour, 8)
        self.assertAlmostEqual(fc.hours[0].precip_prob, 30.0)


class TestWttr(unittest.TestCase):
    def test_parse(self):
        day = TODAY.isoformat()
        data = {
            "current_condition": [{"localObsDateTime": f"{day} 02:13 PM", "observation_time": "01:13 PM",
                                   "temp_C": "5", "FeelsLikeC": "2", "humidity": "81",
                                   "precipMM": "0.0", "windspeedKmph": "17", "winddirDegree": "230",
                                   "uvIndex": "1", "weatherCode": "116",
                                   "lang_de": [{"value": "Teilweise bewölkt"}]}],
            "weather": [{"date": day, "maxtempC": "7", "mintempC": "1", "uvIndex": "1",
                         "astronomy": [{"sunrise": "08:03 AM", "sunset": "03:55 PM"}],
                         "hourly": [{"time": str(h * 100), "tempC": "4", "FeelsLikeC": "1",
                                     "humidity": "80", "precipMM": "0.3", "windspeedKmph": "15",
                                     "WindGustKmph": "30", "winddirDegree": "220",
                                     "chanceofrain": "60", "chanceofsnow": "0",
                                     "weatherCode": "296", "uvIndex": "0"} for h in range(0, 24, 3)]}],
        }
        fc = wttr.parse(data, _loc(), "de")
        self.assertEqual(fc.utc_offset, 3600)
        self.assertEqual(fc.current.description, "Teilweise bewölkt")
        self.assertEqual(fc.days[0].sunset.hour, 15)
        self.assertEqual(len(fc.hours), 8)
        self.assertEqual(fc.hours[1].time.hour, 3)


class TestWeatherAPI(unittest.TestCase):
    def test_parse(self):
        day = TODAY.isoformat()
        epoch = int((datetime(TODAY.year, TODAY.month, TODAY.day, 13, 0) - datetime(1970, 1, 1)).total_seconds())
        data = {
            "location": {"tz_id": "Europe/Berlin", "localtime": f"{day} 14:00", "localtime_epoch": epoch},
            "current": {"last_updated": f"{day} 14:00", "temp_c": 5.0, "feelslike_c": 2.0,
                        "humidity": 80, "precip_mm": 0.0, "wind_kph": 20.0, "gust_kph": 35.0,
                        "wind_degree": 240, "uv": 1.0, "is_day": 1,
                        "condition": {"code": 1003, "text": "Teilweise bewölkt"}},
            "forecast": {"forecastday": [{
                "date": day,
                "day": {"maxtemp_c": 7.0, "mintemp_c": 1.0, "totalprecip_mm": 1.2, "maxwind_kph": 25.0,
                        "avghumidity": 82, "daily_chance_of_rain": 70, "daily_chance_of_snow": 0,
                        "uv": 1.0, "condition": {"code": 1183}},
                "astro": {"sunrise": "08:03 AM", "sunset": "03:55 PM"},
                "hour": [{"time": f"{day} {h:02d}:00", "temp_c": 4.0, "humidity": 80, "precip_mm": 0.1,
                          "wind_kph": 15.0, "gust_kph": 25.0, "wind_degree": 230, "chance_of_rain": 60,
                          "chance_of_snow": 0, "uv": 0.0, "is_day": 0,
                          "condition": {"code": 1183}} for h in range(24)],
            }]},
            "alerts": {"alert": [{"headline": "Sturmwarnung", "severity": "Severe",
                                  "effective": f"{day}T12:00:00+00:00", "expires": f"{day}T20:00:00+00:00",
                                  "desc": "Sturm", "instruction": "Drinnen bleiben"}]},
        }
        fc = weatherapi.parse(data, _loc())
        self.assertEqual(fc.utc_offset, 3600)
        self.assertEqual(fc.alerts[0].severity, "severe")
        self.assertEqual(fc.alerts[0].start.hour, 13)
        self.assertEqual(fc.days[0].condition, "rain")
        self.assertEqual(len(fc.hours), 24)


if __name__ == "__main__":
    unittest.main()
