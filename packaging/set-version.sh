#!/usr/bin/env bash
# Writes a version into the program. Usage: ./set-version.sh <x.y.z>
# All packages read the version from there.
set -euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if [[ ! ${1:-} =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "usage: ./set-version.sh <x.y.z>" >&2
    exit 2
fi
sed -i "s/^__version__ = .*/__version__ = \"$1\"/" "$here/../src/wetter/__init__.py"
