# crawl2md Makefile
# Portable installation for Python package and man page

PYTHON ?= python3
PIP ?= pip
PREFIX ?= /usr/local
MANPREFIX ?= $(PREFIX)/share/man
MAN1DIR ?= $(MANPREFIX)/man1

.PHONY: help dev-install install uninstall man-install man-uninstall build clean distclean test format lint typecheck check

help:
	@echo "crawl2md - Documentation website to Markdown converter"
	@echo ""
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@echo "  help         Show this help message (default)"
	@echo "  dev-install  Install package in development/editable mode"
	@echo "  install      Install package system-wide"
	@echo "  uninstall    Uninstall the package"
	@echo "  man-install  Install man page to $(MAN1DIR)"
	@echo "  man-uninstall Uninstall man page"
	@echo "  build        Build source distribution and wheel"
	@echo "  test         Run tests (requires pytest)"
	@echo "  format       Format code with Black"
	@echo "  lint         Lint code with Ruff"
	@echo "  typecheck    Type check with mypy"
	@echo "  check        Run all checks (format check, lint, typecheck)"
	@echo "  clean        Remove build artifacts"
	@echo "  distclean    Remove all generated files"
	@echo ""
	@echo "Variables:"
	@echo "  PYTHON=$(PYTHON)"
	@echo "  PIP=$(PIP)"
	@echo "  PREFIX=$(PREFIX)"
	@echo "  MAN1DIR=$(MAN1DIR)"

dev-install:
	$(PIP) install -e .

install:
	$(PIP) install .

uninstall:
	$(PIP) uninstall -y crawl2md

man-install: crawl2md.1
	install -d $(DESTDIR)$(MAN1DIR)
	install -m 644 crawl2md.1 $(DESTDIR)$(MAN1DIR)/crawl2md.1
	@echo "Man page installed to $(DESTDIR)$(MAN1DIR)/crawl2md.1"
	@echo "Run 'mandb' or 'makewhatis' if the page is not immediately available"

man-uninstall:
	rm -f $(DESTDIR)$(MAN1DIR)/crawl2md.1

build:
	$(PYTHON) -m build

test:
	$(PYTHON) -m pytest

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf crawl2md.egg-info/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete

distclean: clean
	rm -rf .pytest_cache/
	rm -rf .eggs/
	rm -rf .tox/

format:
	$(PYTHON) -m black crawl2md/

lint:
	$(PYTHON) -m ruff check crawl2md/

typecheck:
	$(PYTHON) -m mypy crawl2md/

check:
	$(PYTHON) -m black --check crawl2md/
	$(PYTHON) -m ruff check crawl2md/
	$(PYTHON) -m mypy crawl2md/
