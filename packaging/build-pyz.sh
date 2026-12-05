#!/bin/sh
# Baut dist/wetter-<version>.pyz – eine einzelne, ausführbare Datei (Linux und Windows):
#   python wetter.pyz Berlin        bzw. unter Linux direkt: ./wetter.pyz Berlin
set -eu
cd "$(dirname "$0")/.."
PYTHON=${PYTHON:-python3}
VERSION=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' src/wetter/__init__.py)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$TMP/app" dist
cp -r src/wetter "$TMP/app/"
find "$TMP/app" -name '__pycache__' -type d -prune -exec rm -rf {} +
cat > "$TMP/app/__main__.py" <<'EOF'
import sys
from wetter.cli import main
sys.exit(main())
EOF
"$PYTHON" -m zipapp "$TMP/app" -o "dist/wetter-$VERSION.pyz" -p "/usr/bin/env python3" -c
echo "dist/wetter-$VERSION.pyz"
