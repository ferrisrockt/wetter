# Design

Why wetter is built the way it is. The [README](../README.md) describes how to use it.

## Requirements

Decided on 2026-12-05:

- Python with the standard library only, 3.11 or newer because of `tomllib`.
- Several weather providers, selectable and configurable: Open-Meteo, Bright Sky (DWD), OpenWeatherMap, WeatherAPI.com and wttr.in.
- Locations by city name or postal code, favourites as aliases in a configuration file. Aliases can be added and removed on the command line.
- Temperature, wind, precipitation and humidity: current, hourly (today and optionally the following days) and as a multi-day forecast.
- Sunrise and sunset, UV index and severe weather warnings.
- Output on the command line. Language and units are configurable, also per country. The defaults are °C and km/h.
- Installation by script and as packages for Arch, Debian, Fedora (RPM), Alpine and Windows.
- The program is called `wetter`. Code, comments and documentation are in English, the output is available in German and English.
- Man pages `wetter(1)` and `wetter.toml(5)`.

Decided on 2026-12-13:

- Releases are created from pull request labels, see [CONTRIBUTING.md](../CONTRIBUTING.md).

## Architecture

- `model.py` defines one data model for all providers, in °C, km/h and mm. Each module in `providers/` converts the response of its service into it.
- `enrich.py` fills in missing values the same way for every provider: daily values from hourly ones, calculated sun times and the feels-like temperature.
- Warnings are independent of the forecast source. With `alerts = "auto"`, the warnings of the provider are used and, for locations in Germany, otherwise those of the DWD via Bright Sky.
- Settings are applied in this order, later ones win: defaults, `[general]`, `[countries.XX]`, alias, command line.
- `i18n.py` contains all output texts.
- `--remove-alias` edits the configuration line by line so that comments are kept. The result is checked with `tomllib` before it is written. If that fails, the file stays unchanged.
- `src/wetter/__init__.py` is the only place that contains the version. All Linux packages install their files with `make install`. `install.sh` and `install.ps1` do not need `make` and therefore list the files themselves.

## Not yet verified

- Live queries of wttr.in, OpenWeatherMap and WeatherAPI.com, and Bright Sky as the forecast provider. These were written from the API documentation and are only tested with sample responses. Open-Meteo and the DWD warnings via Bright Sky have been used live.

## Open points

- Output languages other than German and English.
- German translation of the man pages.
- Weather warnings outside Germany without an API key, for example from MeteoAlarm.
