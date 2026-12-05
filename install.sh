#!/bin/sh
# Installiert wetter ohne Paketmanager.
#
#   ./install.sh                 für den aktuellen Benutzer (~/.local)
#   sudo ./install.sh --system   systemweit (/usr/local)
#   ./install.sh --prefix DIR    beliebiges Präfix
#   ./install.sh --uninstall     wieder entfernen (mit denselben Optionen wie bei der Installation)
#   ./install.sh --pipx          stattdessen über pipx installieren (falls vorhanden)
set -eu

cd "$(dirname "$0")"
PREFIX="${HOME}/.local"
ACTION=install
MODE=make

while [ $# -gt 0 ]; do
    case "$1" in
        --system) PREFIX=/usr/local ;;
        --prefix) shift; PREFIX="$1" ;;
        --prefix=*) PREFIX="${1#*=}" ;;
        --uninstall) ACTION=uninstall ;;
        --pipx) MODE=pipx ;;
        -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unbekannte Option: $1" >&2; exit 2 ;;
    esac
    shift
done

find_python() {
    for py in python3 python; do
        if command -v "$py" >/dev/null 2>&1 &&
           "$py" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
            echo "$py"; return 0
        fi
    done
    return 1
}

if [ "$MODE" = pipx ]; then
    command -v pipx >/dev/null 2>&1 || { echo "pipx nicht gefunden." >&2; exit 1; }
    if [ "$ACTION" = uninstall ]; then pipx uninstall wetter; else pipx install --force .; fi
    exit 0
fi

LIBDIR="$PREFIX/lib/wetter"
BINDIR="$PREFIX/bin"

if [ "$ACTION" = uninstall ]; then
    rm -rf "$LIBDIR" "$PREFIX/share/doc/wetter" "$PREFIX/share/licenses/wetter"
    rm -f "$BINDIR/wetter"
    echo "wetter entfernt aus $PREFIX (Konfiguration in ~/.config/wetter bleibt erhalten)."
    exit 0
fi

PY=$(find_python) || { echo "Python 3.11 oder neuer wird benötigt." >&2; exit 1; }

mkdir -p "$LIBDIR/wetter/providers" "$BINDIR" "$PREFIX/share/doc/wetter"
rm -rf "$LIBDIR/wetter"
mkdir -p "$LIBDIR/wetter/providers"
cp src/wetter/*.py src/wetter/config.example.toml "$LIBDIR/wetter/"
cp src/wetter/providers/*.py "$LIBDIR/wetter/providers/"
cp README.md src/wetter/config.example.toml "$PREFIX/share/doc/wetter/"
# Startskript mit dem gefundenen Python
PYPATH=$(command -v "$PY")
sed -e "s|@LIBDIR@|$LIBDIR|g" -e "s|@BINDIR@|$BINDIR|g" \
    -e "1s|.*|#!$PYPATH|" packaging/wetter.in > "$BINDIR/wetter"
chmod 755 "$BINDIR/wetter"
"$PY" -m compileall -q "$LIBDIR/wetter" >/dev/null 2>&1 || true

echo "wetter installiert: $BINDIR/wetter"
case ":$PATH:" in
    *":$BINDIR:"*) ;;
    *) echo "Hinweis: $BINDIR ist nicht im PATH. Ergänze z. B. in ~/.bashrc:"
       echo "  export PATH=\"$BINDIR:\$PATH\"" ;;
esac
echo "Beispielkonfiguration anlegen: wetter --init-config"
