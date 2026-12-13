# wetter – installation without pip (used by all Linux packages)
#
#   make install PREFIX=/usr DESTDIR=/tmp/pkg
#   make test
#   make arch | make deb | make rpm | make apk | make pyz

NAME     := wetter
PREFIX   ?= /usr/local
BINDIR   ?= $(PREFIX)/bin
LIBDIR   ?= $(PREFIX)/lib/$(NAME)
DOCDIR   ?= $(PREFIX)/share/doc/$(NAME)
LICDIR   ?= $(PREFIX)/share/licenses/$(NAME)
MANDIR   ?= $(PREFIX)/share/man
PYTHON   ?= python3
DESTDIR  ?=

.PHONY: all install compile uninstall test arch deb rpm apk pyz clean

all:
	@echo "Targets: install, compile, uninstall, test, arch, deb, rpm, apk, pyz, clean"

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

# Bytecode for the installed files. Package managers change file times, so Python has
# to compare the contents instead.
compile:
	$(PYTHON) -m compileall -q --invalidation-mode checked-hash -d "$(LIBDIR)" "$(DESTDIR)$(LIBDIR)"

uninstall:
	rm -rf "$(DESTDIR)$(LIBDIR)" "$(DESTDIR)$(DOCDIR)" "$(DESTDIR)$(LICDIR)"
	rm -f "$(DESTDIR)$(BINDIR)/$(NAME)" "$(DESTDIR)$(MANDIR)/man1/wetter.1" "$(DESTDIR)$(MANDIR)/man5/wetter.toml.5"

test:
	$(PYTHON) -m unittest discover -s tests -v

# Packages, see packaging/build.sh
arch deb rpm apk:
	packaging/build.sh $@

# Single file for Windows/Linux: python wetter.pyz
pyz:
	packaging/build-pyz.sh

clean:
	rm -rf dist build
	find . -name '__pycache__' -type d -prune -exec rm -rf {} +
