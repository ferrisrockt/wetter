# wetter

Wetter auf der Kommandozeile für Linux und Windows. Reines Python (3.11+), ohne externe Abhängigkeiten.

- **Orte:** Stadtname, Postleitzahl, Koordinaten oder Alias (Favorit) aus der Konfiguration
- **Daten:** aktuelles Wetter, Stundenwerte (heute oder mehrere Tage), Vorhersage über mehrere Tage
- **Werte:** Temperatur (auch gefühlt), Wind und Böen, Niederschlag und Wahrscheinlichkeit, Luftfeuchte, UV-Index, Sonnenauf- und -untergang
- **Wetterwarnungen:** amtliche DWD-Warnungen für Deutschland, weltweit über WeatherAPI.com oder OpenWeatherMap One Call
- **Wetterdienste:** Open-Meteo, Bright Sky (DWD), OpenWeatherMap, WeatherAPI.com und wttr.in, wählbar und konfigurierbar
- **Sprache und Einheiten:** Deutsch oder Englisch; °C/°F, km/h, m/s, mph, Knoten oder Beaufort, mm oder inch; einstellbar pro Land, pro Alias oder per Option

## Beispiele

```sh
wetter Berlin
wetter 10115                     # PLZ, Land aus der Konfiguration (Standard: DE)
wetter AT-1010 "Paris, FR"       # mehrere Orte, Land explizit angegeben
wetter 8010 -c AT                # PLZ in Österreich
wetter home                      # Alias
wetter home -H 3 -s 3            # Stundenwerte für 3 Tage im 3-Stunden-Raster
wetter München -d 10 -H 0        # 10 Tage Vorhersage, keine Stundenwerte
wetter Hamburg -n                # nur aktuelles Wetter und Warnungen
wetter München -p brightsky      # DWD-Daten
wetter "New York, US" -u imperial -l en
wetter 52.52,13.41 --json        # Koordinaten, Ausgabe als JSON
wetter --search Neustadt         # Treffer der Ortssuche anzeigen
wetter --add-alias oma 8010 -c AT
wetter --list-providers
```

Ortsnamen mit Leerzeichen in Anführungszeichen setzen (`wetter "Frankfurt am Main"`). Ohne Anführungszeichen wird jedes Wort als eigener Ort abgefragt. Koordinaten mit Minuszeichen brauchen ein `--` davor: `wetter -- -33.92,18.42`.

## Wetterdienste

| Name             | API-Key | Tage | Stundenraster | UV   | Warnungen        | Gebiet      |
|------------------|---------|------|---------------|------|------------------|-------------|
| `open-meteo`     | nein    | 16   | 1 h           | ja   | –                | weltweit    |
| `brightsky`      | nein    | 10   | 1 h           | nein | ja (DWD)         | Deutschland |
| `openweathermap` | ja      | 5/8  | 3 h / 1 h     | One Call | nur One Call 3.0 | weltweit |
| `weatherapi`     | ja      | 3    | 1 h           | ja   | ja               | weltweit    |
| `wttr`           | nein    | 3    | 3 h           | ja   | –                | weltweit    |

Mit `alerts = "auto"`, der Voreinstellung, kommen die Warnungen vom gewählten Dienst. Liefert der Dienst keine, werden für Orte in Deutschland automatisch die DWD-Warnungen über Bright Sky abgefragt. So lassen sich z. B. Open-Meteo-Vorhersage und DWD-Warnungen kombinieren.

Fehlen bei einem Dienst Werte, ergänzt wetter sie so weit möglich: Sonnenzeiten werden astronomisch berechnet, die gefühlte Temperatur über Windchill bzw. Hitzeindex, Tageswerte aus den Stundenwerten. Was ein Dienst gar nicht liefert, etwa UV bei Bright Sky, wird als `–` angezeigt.

## Konfiguration

```sh
wetter --init-config     # legt eine kommentierte Beispielkonfiguration an
wetter --config-path     # zeigt den Pfad
```

- Linux: `~/.config/wetter/config.toml`, systemweit `/etc/wetter/config.toml`
- Windows: `%APPDATA%\wetter\config.toml`
- anderer Pfad: `--config DATEI` oder Umgebungsvariable `WETTER_CONFIG`

```toml
[general]
provider = "open-meteo"
language = "auto"          # auto | de | en
units = "metric"           # metric | imperial | uk | si | auto (nach Land)
# wind = "m/s"             # einzelne Einheit überschreiben
country = "DE"             # Standard-Land für Postleitzahlen
default_location = "home"
days = 5
hourly_days = 1

[aliases]
home = "10115"
oma = { query = "8010", country = "AT" }
huette = { lat = 47.4211, lon = 10.9853, name = "Zugspitze", provider = "brightsky" }

[countries.US]             # gilt für alle Orte in den USA
units = "imperial"
language = "en"

[countries.DE]
provider = "brightsky"

[providers.openweathermap]
api_key = "…"              # oder Umgebungsvariable WETTER_OPENWEATHERMAP_KEY
onecall = false

[providers.weatherapi]
api_key = "…"              # oder WETTER_WEATHERAPI_KEY
```

Vorrang (spätere gewinnt): Voreinstellungen → `[general]` → `[countries.XX]` → Alias → Kommandozeile.

Gefundene Orte werden zwischengespeichert, unter Linux in `~/.cache/wetter/geocode.json`, unter Windows in `%LOCALAPPDATA%\wetter\cache`. Ein Ort wird also nur einmal gesucht. Abschalten lässt sich das mit `cache = false`.

## Installation

### Linux: Skript

```sh
./install.sh                  # für den aktuellen Benutzer nach ~/.local
sudo ./install.sh --system    # systemweit nach /usr/local
./install.sh --uninstall
./install.sh --pipx           # alternativ über pipx
```

### Linux: Pakete

Alle Pakete installieren nach `/usr/lib/wetter` mit dem Startskript `/usr/bin/wetter`. Sie hängen nur von `python3 >= 3.11` ab.

| Distribution          | Bauen                                                                                         | Installieren |
|-----------------------|-----------------------------------------------------------------------------------------------|--------------|
| Debian/Ubuntu         | `make deb` → `dist/wetter_0.1.0-1_all.deb`                                                     | `sudo apt install ./dist/wetter_0.1.0-1_all.deb` |
| Arch                  | `cd packaging/arch && makepkg -si` (oder `make arch` → `dist/`)                                  | (macht `makepkg -si`) |
| Fedora/openSUSE/RHEL  | `make dist && rpmbuild -ta dist/wetter-0.1.0.tar.gz`                                           | `sudo dnf install ~/rpmbuild/RPMS/noarch/wetter-*.rpm` |
| Alpine                | `make dist && cp dist/wetter-*.tar.gz packaging/alpine/ && cd packaging/alpine && abuild checksum && abuild -r` | `apk add --allow-untrusted …` |

Hinweis: Ubuntu 22.04 hat nur Python 3.10. Dort `python3.11` nachinstallieren oder pipx mit einem neueren Python verwenden.

### Windows

- **Skript** (benötigt Python 3.11+, z. B. `winget install Python.Python.3.12`):
  ```powershell
  powershell -ExecutionPolicy Bypass -File install.ps1
  ```
- **Pakete bauen**: `packaging\windows\build.ps1` erzeugt
  - `dist\wetter-0.1.0.pyz`: Einzeldatei, Aufruf mit `py wetter-0.1.0.pyz Berlin`
  - `dist\wetter.exe`: eigenständige EXE, kein Python nötig (PyInstaller)
  - `dist\wetter-0.1.0-setup.exe`: Installer mit PATH-Eintrag, nur wenn Inno Setup 6 installiert ist
- **pip/pipx**: `pipx install .`

Emoji-Symbole erscheinen im Windows Terminal. In der alten Konsole (conhost) werden automatisch ASCII-Symbole verwendet; erzwingen lässt sich das mit `--icons ascii`.

## Entwicklung

```sh
make test                         # Unit-Tests (ohne Netzwerk)
PYTHONPATH=src python3 -m wetter Berlin
```
