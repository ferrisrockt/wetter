# Build with ../build.sh rpm, which passes in project and pkgver.
# Bytecode is compiled by the Makefile.
%global __brp_python_bytecompile %{nil}

Name:           wetter
Version:        %{pkgver}
Release:        1
Summary:        Weather on the command line from several providers
License:        MIT
BuildArch:      noarch
Requires:       python3 >= 3.11

%description
wetter shows current weather, hourly values, multi-day forecast, sunrise and
sunset, UV index and weather warnings for cities, postal codes, aliases or
coordinates. Providers: Open-Meteo, Bright Sky (DWD), OpenWeatherMap,
WeatherAPI.com and wttr.in. German and English output, configurable units.

%install
make -C "%{project}" install compile DESTDIR="%{buildroot}" PREFIX=/usr

%check
make -C "%{project}" test

%files
/usr/bin/wetter
/usr/lib/wetter
/usr/share/man/man1/wetter.1*
/usr/share/man/man5/wetter.toml.5*
%doc /usr/share/doc/wetter
%license /usr/share/licenses/wetter
