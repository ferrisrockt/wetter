# Bauen (Fedora/openSUSE/RHEL 9+):
#   make dist
#   rpmbuild -ta dist/wetter-0.1.0.tar.gz
# oder:  cp dist/wetter-0.1.0.tar.gz ~/rpmbuild/SOURCES/ && rpmbuild -bb packaging/rpm/wetter.spec
%global debug_package %{nil}
# Python-Bytecode-Kompilierung übernimmt %install selbst
%global __brp_python_bytecompile %{nil}

Name:           wetter
Version:        0.1.0
Release:        1%{?dist}
Summary:        Weather on the command line from several providers
License:        MIT
URL:            https://github.com/
Source0:        %{name}-%{version}.tar.gz
BuildArch:      noarch
BuildRequires:  make
BuildRequires:  python3 >= 3.11
Requires:       python3 >= 3.11

%description
wetter shows current weather, hourly values, multi-day forecast, sunrise and
sunset, UV index and weather warnings for cities, postal codes, aliases or
coordinates. Providers: Open-Meteo, Bright Sky (DWD), OpenWeatherMap,
WeatherAPI.com and wttr.in. German and English output, configurable units.

%prep
%autosetup

%build
# nichts zu bauen (reines Python)

%check
python3 -m unittest discover -s tests

%install
make install DESTDIR=%{buildroot} PREFIX=%{_prefix} \
     LIBDIR=%{_prefix}/lib/%{name} DOCDIR=%{_docdir}/%{name} LICDIR=%{_licensedir}/%{name}
python3 -m compileall -q -d %{_prefix}/lib/%{name} %{buildroot}%{_prefix}/lib/%{name}

%files
%license %{_licensedir}/%{name}/LICENSE
%doc %{_docdir}/%{name}
%{_bindir}/%{name}
%{_prefix}/lib/%{name}

%changelog
* Sat Dec 05 2026 wetter maintainers - 0.1.0-1
- Erste Version
