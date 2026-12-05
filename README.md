# wetter

Weather on the command line for Linux and Windows. Pure Python (3.11+) with no external dependencies.

- **Locations:** city name, postal code, coordinates or an alias (favourite) from the configuration
- **Data:** current weather, hourly values (today or several days), multi-day forecast
- **Values:** temperature (including feels-like), wind and gusts, precipitation and its probability, humidity, UV index, sunrise and sunset
- **Weather warnings:** official DWD warnings for Germany, worldwide via WeatherAPI.com or OpenWeatherMap One Call
- **Providers:** Open-Meteo, Bright Sky (DWD), OpenWeatherMap, WeatherAPI.com and wttr.in, selectable and configurable
- **Language and units:** English or German; °C/°F, km/h, m/s, mph, knots or Beaufort, mm or inch; configurable per country, per alias or by option

## Examples

```sh
wetter Berlin
wetter 10115                     # postal code, country from the configuration (default: DE)
wetter AT-1010 "Paris, FR"       # several locations, explicit country
wetter 8010 -c AT                # postal code in Austria
wetter home                      # alias
wetter home -H 3 -s 3            # hourly values for 3 days in 3-hour steps
wetter Munich -d 10 -H 0         # 10-day forecast, no hourly values
wetter Hamburg -n                # current weather and warnings only
wetter Munich -p brightsky       # DWD data
wetter "New York, US" -u imperial -l en
wetter 52.52,13.41 --json        # coordinates, JSON output
wetter --search Neustadt         # show the matches of the location search
wetter --add-alias oma 8010 -c AT
wetter --remove-alias oma        # remove the alias again
wetter --list-providers
```

Put place names containing spaces in quotes (`wetter "Frankfurt am Main"`). Without quotes every word is queried as a separate location. Coordinates with a minus sign need a `--` before them: `wetter -- -33.92,18.42`.

## Weather providers

| Name             | API key | Days | Hourly step | UV       | Warnings          | Coverage  |
|------------------|---------|------|-------------|----------|-------------------|-----------|
| `open-meteo`     | no      | 16   | 1 h         | yes      | –                 | worldwide |
| `brightsky`      | no      | 10   | 1 h         | no       | yes (DWD)         | Germany   |
| `openweathermap` | yes     | 5/8  | 3 h / 1 h   | One Call | One Call 3.0 only | worldwide |
| `weatherapi`     | yes     | 3    | 1 h         | yes      | yes               | worldwide |
| `wttr`           | no      | 3    | 3 h         | yes      | –                 | worldwide |

With `alerts = "auto"`, the default, warnings come from the selected provider. If the provider has none, the DWD warnings are fetched via Bright Sky for locations in Germany. This way an Open-Meteo forecast can be combined with DWD warnings.

When a provider lacks values, wetter fills them in where possible: sun times are calculated astronomically, the feels-like temperature via wind chill or heat index, and daily values from the hourly values. Anything a provider does not supply at all, such as UV at Bright Sky, is shown as `–`.

## Configuration

```sh
wetter --init-config     # creates a commented example configuration
wetter --config-path     # shows the path
```

- Linux: `~/.config/wetter/config.toml`, system-wide `/etc/wetter/config.toml`
- Windows: `%APPDATA%\wetter\config.toml`
- other path: `--config FILE` or environment variable `WETTER_CONFIG`

```toml
[general]
provider = "open-meteo"
language = "auto"          # auto | de | en
units = "metric"           # metric | imperial | uk | si | auto (by country)
# wind = "m/s"             # override a single unit
country = "DE"             # default country for postal codes
default_location = "home"
days = 5
hourly_days = 1

[aliases]
home = "10115"
oma = { query = "8010", country = "AT" }
hut = { lat = 47.4211, lon = 10.9853, name = "Zugspitze", provider = "brightsky" }

[countries.US]             # applies to all locations in the USA
units = "imperial"
language = "en"

[countries.DE]
provider = "brightsky"

[providers.openweathermap]
api_key = "…"              # or environment variable WETTER_OPENWEATHERMAP_KEY
onecall = false

[providers.weatherapi]
api_key = "…"              # or WETTER_WEATHERAPI_KEY
```

Precedence (later wins): defaults → `[general]` → `[countries.XX]` → alias → command line.

Aliases can be managed from the command line: `wetter --add-alias NAME LOCATION` saves a location with its resolved coordinates, `wetter --remove-alias NAME` removes an alias again (comments and all other settings in the file are kept), and `wetter --list-aliases` lists them.

Locations that were found are cached, on Linux in `~/.cache/wetter/geocode.json`, on Windows in `%LOCALAPPDATA%\wetter\cache`. Each location is therefore searched only once. Turn this off with `cache = false`.

## Installation

### Linux: script

```sh
./install.sh                  # for the current user into ~/.local
sudo ./install.sh --system    # system-wide into /usr/local
./install.sh --uninstall
./install.sh --pipx           # alternatively via pipx
```

### Linux: packages

All packages install into `/usr/lib/wetter` with the launcher `/usr/bin/wetter`. They depend only on `python3 >= 3.11`.

| Distribution         | Build                                                                                         | Install |
|----------------------|-----------------------------------------------------------------------------------------------|---------|
| Debian/Ubuntu        | `make deb` → `dist/wetter_0.1.0-1_all.deb`                                                     | `sudo apt install ./dist/wetter_0.1.0-1_all.deb` |
| Arch                 | `cd packaging/arch && makepkg -si` (or `make arch` → `dist/`)                                  | (done by `makepkg -si`) |
| Fedora/openSUSE/RHEL | `make dist && rpmbuild -ta dist/wetter-0.1.0.tar.gz`                                           | `sudo dnf install ~/rpmbuild/RPMS/noarch/wetter-*.rpm` |
| Alpine               | `make dist && cp dist/wetter-*.tar.gz packaging/alpine/ && cd packaging/alpine && abuild checksum && abuild -r` | `apk add --allow-untrusted …` |

Note: Ubuntu 22.04 only ships Python 3.10. Install `python3.11` there, or use pipx with a newer Python.

### Windows

- **Script** (needs Python 3.11+, e.g. `winget install Python.Python.3.12`):
  ```powershell
  powershell -ExecutionPolicy Bypass -File install.ps1
  ```
- **Building packages**: `packaging\windows\build.ps1` creates
  - `dist\wetter-0.1.0.pyz`: single file, run with `py wetter-0.1.0.pyz Berlin`
  - `dist\wetter.exe`: standalone EXE, no Python needed (PyInstaller)
  - `dist\wetter-0.1.0-setup.exe`: installer that adds wetter to PATH, only if Inno Setup 6 is installed
- **pip/pipx**: `pipx install .`

Emoji icons appear in Windows Terminal. The classic console (conhost) automatically uses ASCII symbols; force this with `--icons ascii`.

## Documentation

- `man wetter`: all options, providers, environment variables, files and examples
- `man wetter.toml`: every configuration setting
- `wetter --help`: short overview (also on Windows, where there are no man pages)

The man pages are in `man/` and are installed by `install.sh` and all Linux packages. To read them without installing: `man ./man/wetter.1`.

## Development

```sh
make test                         # unit tests (no network)
PYTHONPATH=src python3 -m wetter Berlin
```
