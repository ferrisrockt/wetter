# wetter – installation without pip (for distribution packages and install.sh)
#
#   make install PREFIX=/usr DESTDIR=/tmp/pkg
#   make test
#   make deb | make arch | make pyz | make dist

NAME     := wetter
VERSION  := $(shell sed -n 's/^__version__ = "\(.*\)"/\1/p' src/wetter/__init__.py)
PREFIX   ?= /usr/local
BINDIR   ?= $(PREFIX)/bin
LIBDIR   ?= $(PREFIX)/lib/$(NAME)
DOCDIR   ?= $(PREFIX)/share/doc/$(NAME)
LICDIR   ?= $(PREFIX)/share/licenses/$(NAME)
MANDIR   ?= $(PREFIX)/share/man
PYTHON   ?= python3
DESTDIR  ?=

SOURCES  := $(wildcard src/wetter/*.py) $(wildcard src/wetter/providers/*.py) src/wetter/config.example.toml

.PHONY: all install uninstall test dist deb arch pyz clean

all:
	@echo "Targets: install, uninstall, test, dist, deb, arch, pyz, clean"

install:
	install -d "$(DESTDIR)$(LIBDIR)/wetter/providers" "$(DESTDIR)$(BINDIR)" "$(DESTDIR)$(DOCDIR)"
	install -m 644 src/wetter/*.py src/wetter/config.example.toml "$(DESTDIR)$(LIBDIR)/wetter/"
	install -m 644 src/wetter/providers/*.py "$(DESTDIR)$(LIBDIR)/wetter/providers/"
	sed -e 's|@LIBDIR@|$(LIBDIR)|g' -e 's|@BINDIR@|$(BINDIR)|g' packaging/wetter.in > "$(DESTDIR)$(BINDIR)/$(NAME)"
	chmod 755 "$(DESTDIR)$(BINDIR)/$(NAME)"
	install -m 644 README.md src/wetter/config.example.toml "$(DESTDIR)$(DOCDIR)/"
	install -D -m 644 LICENSE "$(DESTDIR)$(LICDIR)/LICENSE"
	install -D -m 644 man/wetter.1 "$(DESTDIR)$(MANDIR)/man1/wetter.1"
	install -D -m 644 man/wetter.toml.5 "$(DESTDIR)$(MANDIR)/man5/wetter.toml.5"

uninstall:
	rm -rf "$(DESTDIR)$(LIBDIR)" "$(DESTDIR)$(DOCDIR)" "$(DESTDIR)$(LICDIR)"
	rm -f "$(DESTDIR)$(BINDIR)/$(NAME)" "$(DESTDIR)$(MANDIR)/man1/wetter.1" "$(DESTDIR)$(MANDIR)/man5/wetter.toml.5"

test:
	$(PYTHON) -m unittest discover -s tests -v

# Source tarball for RPM / APKBUILD
dist: dist/$(NAME)-$(VERSION).tar.gz
dist/$(NAME)-$(VERSION).tar.gz: $(SOURCES) Makefile README.md LICENSE pyproject.toml packaging/wetter.in man/wetter.1 man/wetter.toml.5
	mkdir -p dist
	tar --transform 's|^|$(NAME)-$(VERSION)/|' --exclude='__pycache__' \
		--exclude='packaging/arch/src' --exclude='packaging/arch/pkg' --exclude='*.pkg.tar.*' -czf $@ \
		src tests man packaging Makefile README.md LICENSE pyproject.toml install.sh install.ps1

# Arch package, built straight from this directory
arch:
	cd packaging/arch && makepkg -f
	mkdir -p dist && mv packaging/arch/*.pkg.tar.* dist/
	cd packaging/arch && rm -rf src pkg

deb:
	packaging/debian/build-deb.sh

# Single file for Windows/Linux: python wetter.pyz
pyz: dist/$(NAME)-$(VERSION).pyz
dist/$(NAME)-$(VERSION).pyz: $(SOURCES)
	packaging/build-pyz.sh

clean:
	rm -rf dist build
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
