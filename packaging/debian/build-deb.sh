#!/bin/sh
# Builds dist/wetter_<version>_all.deb with dpkg-deb (Debian 12+, Ubuntu 23.04+).
# Python bytecode is generated on installation (postinst).
set -eu
cd "$(dirname "$0")/../.."
VERSION=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' src/wetter/__init__.py)
REVISION=${REVISION:-1}
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
chmod 755 "$STAGE"

make install DESTDIR="$STAGE" PREFIX=/usr DOCDIR=/usr/share/doc/wetter LICDIR=/usr/share/doc/wetter >/dev/null
# Debian ships the license as the copyright file
mv "$STAGE/usr/share/doc/wetter/LICENSE" "$STAGE/usr/share/doc/wetter/copyright"
gzip -9n "$STAGE/usr/share/doc/wetter/README.md"
gzip -9n "$STAGE/usr/share/man/man1/wetter.1" "$STAGE/usr/share/man/man5/wetter.toml.5"

mkdir -p "$STAGE/DEBIAN"
SIZE=$(du -sk --exclude=DEBIAN "$STAGE" | cut -f1)
cat > "$STAGE/DEBIAN/control" <<EOF
Package: wetter
Version: $VERSION-$REVISION
Section: utils
Priority: optional
Architecture: all
Depends: python3 (>= 3.11)
Installed-Size: $SIZE
Maintainer: wetter maintainers <root@localhost>
Description: Weather on the command line from several providers
 Shows current weather, hourly values, multi-day forecast, sunrise/sunset,
 UV index and weather warnings for cities, postal codes, aliases or
 coordinates. Providers: Open-Meteo, Bright Sky (DWD), OpenWeatherMap,
 WeatherAPI.com and wttr.in. German and English output, configurable units.
EOF
cat > "$STAGE/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = configure ] && command -v python3 >/dev/null 2>&1; then
    python3 -m compileall -q /usr/lib/wetter >/dev/null 2>&1 || true
fi
EOF
cat > "$STAGE/DEBIAN/prerm" <<'EOF'
#!/bin/sh
set -e
find /usr/lib/wetter -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
EOF
chmod 755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/prerm"

mkdir -p dist
OUT="dist/wetter_${VERSION}-${REVISION}_all.deb"
dpkg-deb --root-owner-group -Zxz --build "$STAGE" "$OUT" >/dev/null
echo "$OUT"
