#!/usr/bin/env bash
# Builds packages into dist/. Usage: ./build.sh arch|deb|rpm|apk ...
# The Windows packages are built by windows/build.ps1.
set -euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
project=$(dirname -- "$here")
dist=$project/dist
version=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' "$project/src/wetter/__init__.py")
authors='The wetter authors <root@localhost>'

die() { printf 'Error: %s\n' "$*" >&2; exit 1; }

# need <command> <Arch package> <Debian package> <Fedora package>
need() {
    command -v "$1" >/dev/null \
        || die "$1 not found. Package name: $2 (Arch), $3 (Debian/Ubuntu), $4 (Fedora)."
}

# makepkg and abuild record the folder they run in. Building a copy under /tmp keeps
# the user name and home directory out of the package.
copy_project() {
    mkdir "$1"
    cp -r "$project"/{LICENSE,Makefile,README.md,man,packaging,src,tests} "$1"
}

build_arch() {
    command -v makepkg >/dev/null || die "makepkg not found. This package can only be built on Arch."
    copy_project "$work/arch"
    (cd "$work/arch/packaging/arch" && PACKAGER="Unknown Packager" PKGDEST=$dist \
        BUILDDIR=$work/build makepkg --force)
}

build_deb() {
    need dpkg-deb dpkg dpkg dpkg
    local root=$work/deb doc=$work/deb/usr/share/doc/wetter
    make -C "$project" install DESTDIR="$root" PREFIX=/usr LICDIR=/usr/share/doc/wetter >/dev/null
    # Debian expects the license under this name.
    mv "$doc/LICENSE" "$doc/copyright"
    gzip -9n "$doc/README.md" "$root"/usr/share/man/man*/*
    install -d -m 755 "$root/DEBIAN"
    cat >"$root/DEBIAN/control" <<CONTROL
Package: wetter
Version: $version-1
Architecture: all
Maintainer: $authors
Installed-Size: $(du -sk "$root/usr" | cut -f1)
Section: utils
Priority: optional
Depends: python3 (>= 3.11), ca-certificates, tzdata
Description: Weather on the command line from several providers
 Shows current weather, hourly values, multi-day forecast, sunrise/sunset,
 UV index and weather warnings for cities, postal codes, aliases or
 coordinates. Providers: Open-Meteo, Bright Sky (DWD), OpenWeatherMap,
 WeatherAPI.com and wttr.in. German and English output, configurable units.
CONTROL
    # The bytecode depends on the installed Python, so it is created on installation.
    cat >"$root/DEBIAN/postinst" <<'POSTINST'
#!/bin/sh
set -e
if [ "$1" = configure ]; then
    python3 -m compileall -q /usr/lib/wetter || true
fi
POSTINST
    cat >"$root/DEBIAN/prerm" <<'PRERM'
#!/bin/sh
set -e
find /usr/lib/wetter -name __pycache__ -type d -prune -exec rm -rf {} +
PRERM
    chmod 755 "$root/DEBIAN/postinst" "$root/DEBIAN/prerm"
    # xz can be read by older Debian and Ubuntu releases as well.
    dpkg-deb --root-owner-group -Zxz --build "$root" "$dist/wetter_$version-1_all.deb"
}

build_rpm() {
    need rpmbuild rpm-tools rpm rpm-build
    rpmbuild -bb \
        --define "_topdir $work/rpm" --define "_rpmdir $dist" --define "_buildhost localhost" \
        --define "_build_name_fmt %%{NAME}-%%{VERSION}-%%{RELEASE}.%%{ARCH}.rpm" \
        --define "project $project" --define "pkgver $version" \
        "$here/rpm/wetter.spec"
}

build_apk() {
    command -v abuild >/dev/null || die "abuild not found. This package can only be built on Alpine (alpine-sdk)."
    copy_project "$work/apk"
    # Signed with a throwaway key, hence "apk add --allow-untrusted".
    export ABUILD_USERDIR=$work/abuild PACKAGER=$authors
    mkdir "$ABUILD_USERDIR"
    local -a root=()
    if ((EUID == 0)); then root=(-F); fi
    abuild-keygen -a -n
    # Without arguments, abuild would also create a repository index, for which the key
    # would have to be installed on the system.
    (cd "$work/apk/packaging/alpine" && abuild "${root[@]}" -d -P "$work/repo" \
        validate clean fetch unpack prepare build check rootpkg)
    find "$work/repo" -name 'wetter*.apk' -exec cp {} "$dist" \;
}

(($# > 0)) || die "usage: ./build.sh arch|deb|rpm|apk ..."
for format in "$@"; do
    [[ $format =~ ^(arch|deb|rpm|apk)$ ]] || die "Unknown package format '$format' (allowed: arch, deb, rpm, apk)."
done

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$dist"
for format in "$@"; do
    "build_$format"
done
ls -l "$dist"
