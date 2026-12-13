#!/bin/sh
# Installs wetter without a package manager.
#
#   ./install.sh                 for the current user (~/.local)
#   sudo ./install.sh --system   system-wide (/usr/local)
#   ./install.sh --prefix DIR    any prefix
#   ./install.sh --uninstall     remove again (use the same options as for installing)
#   ./install.sh --pipx          install via pipx instead (if available)
set -eu

cd "$(dirname "$0")"
PREFIX="${HOME}/.local"
ACTION=install
MODE="make"

while [ $# -gt 0 ]; do
    case "$1" in
        --system) PREFIX=/usr/local ;;
        --prefix) shift; PREFIX="$1" ;;
        --prefix=*) PREFIX="${1#*=}" ;;
        --uninstall) ACTION=uninstall ;;
        --pipx) MODE=pipx ;;
        -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "Unknown option: $1" >&2; exit 2 ;;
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
    command -v pipx >/dev/null 2>&1 || { echo "pipx not found." >&2; exit 1; }
    if [ "$ACTION" = uninstall ]; then pipx uninstall wetter; else pipx install --force .; fi
    exit 0
fi

LIBDIR="$PREFIX/lib/wetter"
BINDIR="$PREFIX/bin"

if [ "$ACTION" = uninstall ]; then
    rm -rf "$LIBDIR" "$PREFIX/share/doc/wetter" "$PREFIX/share/licenses/wetter"
    rm -f "$BINDIR/wetter" "$PREFIX/share/man/man1/wetter.1" "$PREFIX/share/man/man5/wetter.toml.5"
    echo "wetter removed from $PREFIX (configuration in ~/.config/wetter is kept)."
    exit 0
fi

PY=$(find_python) || { echo "Python 3.11 or newer is required." >&2; exit 1; }

rm -rf "$LIBDIR/wetter"
mkdir -p "$LIBDIR/wetter/providers" "$BINDIR" "$PREFIX/share/doc/wetter"
cp src/wetter/*.py src/wetter/config.example.toml "$LIBDIR/wetter/"
cp src/wetter/providers/*.py "$LIBDIR/wetter/providers/"
cp README.md src/wetter/config.example.toml "$PREFIX/share/doc/wetter/"
mkdir -p "$PREFIX/share/man/man1" "$PREFIX/share/man/man5"
cp man/wetter.1 "$PREFIX/share/man/man1/"
cp man/wetter.toml.5 "$PREFIX/share/man/man5/"
# Launcher pinned to the Python interpreter found above
PYPATH=$(command -v "$PY")
sed -e "s|@LIBDIR@|$LIBDIR|g" -e "s|@BINDIR@|$BINDIR|g" \
    -e "1s|.*|#!$PYPATH|" packaging/wetter.in > "$BINDIR/wetter"
chmod 755 "$BINDIR/wetter"
"$PY" -m compileall -q "$LIBDIR/wetter" >/dev/null 2>&1 || true

echo "wetter installed: $BINDIR/wetter"
case ":$PATH:" in
    *":$BINDIR:"*) ;;
    *) echo "Note: $BINDIR is not in PATH. Add for example to ~/.bashrc:"
       echo "  export PATH=\"$BINDIR:\$PATH\"" ;;
esac
echo "Create an example configuration: wetter --init-config"
