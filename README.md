# docs2md

Crawl documentation websites and convert them to Markdown files.

`docs2md` is a command-line tool that:

- Crawls documentation websites using breadth-first search
- Extracts the main content from each page
- Converts HTML to clean Markdown
- Adds optional Obsidian-compatible YAML frontmatter
- Mirrors the URL structure as a local directory tree

## Installation

### Using pip

```bash
pip install .
```

### Using pipx (recommended for CLI tools)

```bash
pipx install .
```

### Development install

```bash
make dev-install
# or
pip install -e .
```

### Installing the man page

```bash
sudo make man-install
```

## Quick Start

Crawl an entire documentation site:

```bash
docs2md -s https://docs.example.com/
```

Crawl only a specific section:

```bash
docs2md -s https://docs.example.com/tutorial/ -p /tutorial
```

Crawl with custom output directory and tags:

```bash
docs2md -s https://docs.example.com/ -o my-docs -t docs reference
```

Crawl with interactive TUI for real-time monitoring:

```bash
docs2md -s https://docs.example.com/ --ui curses
```

Crawl with deduplication to skip duplicate content:

```bash
docs2md -s https://docs.example.com/ --dedupe
```

## Usage

```
docs2md [options]

Options:
  -s, --start URL           Starting URL to crawl (required)
  -b, --base BASE_URL       Base URL to constrain crawling
  -o, --output DIR          Output directory (default: docs-md)
  -t, --tags TAG [TAG ...]  Tags for YAML frontmatter
  -p, --restrict-prefix PREFIX  Only crawl paths starting with PREFIX
  -d, --delay SECONDS       Delay between requests (default: 0.3)
  -m, --max-pages N         Maximum pages to process
  --no-frontmatter          Disable YAML frontmatter
  --user-agent STRING       Custom User-Agent header
  -v, --verbose             Enable verbose logging
  --ui {plain,curses}       UI mode (default: plain)
  --dedupe                  Enable content deduplication
  --dedupe-scope {body}     Deduplication scope (default: body)
  --version                 Show version and exit
```

## Output Format

### Directory Structure

URLs are mapped to local files:

| URL | File |
|-----|------|
| `https://example.com/` | `docs-md/index.md` |
| `https://example.com/intro/` | `docs-md/intro.md` |
| `https://example.com/guide/` | `docs-md/guide/index.md` |
| `https://example.com/guide/api/` | `docs-md/guide/api.md` |

### YAML Frontmatter

By default, each file includes Obsidian-compatible frontmatter:

```yaml
---
title: "Page Title"
source: https://example.com/page/
created: 2025-12-01
tags:
  - docs
  - tutorial
---
```

Use `--no-frontmatter` to disable this.

## Interactive TUI Mode

The curses-based TUI provides real-time monitoring and control for long-running crawls.

### Launching TUI Mode

```bash
docs2md -s https://docs.example.com/ --ui curses
```

### TUI Features

**Real-time Statistics:**
- Pages processed, files saved, duplicates skipped, errors
- Current URL being crawled
- Queue size and elapsed time
- Current crawl speed (delay between requests)

**Interactive Controls:**

| Key | Action | Description |
|-----|--------|-------------|
| `q` | Quit | Stop crawl and exit (prompts to save speed changes) |
| `p` | Pause/Resume | Pause or resume the crawl |
| `+` | Speed Up | Decrease delay between requests (faster) |
| `-` | Slow Down | Increase delay between requests (slower) |
| `↑` | Scroll Up | Scroll log window up |
| `↓` | Scroll Down | Scroll log window down |

**Adaptive Layout:**
- Works on terminals as small as 1 line (graceful degradation)
- Automatically adjusts panel visibility based on terminal size
- Shows warning when terminal is too small for full view
- Handles terminal resize without crashes

**Error Handling:**
- Terminal always restored on exit (even on crashes)
- Crawler errors displayed in overlay panel
- Clean exit with 'q' even in error state

**Speed Persistence:**
When you exit the TUI with 'q', if you changed the crawl speed using +/-, you'll be prompted:
```
Delay changed from 0.3s to 0.5s during session.
Save new delay to config? [y/N]:
```

Answer 'y' to save the new delay to your config file for future runs.

### TUI Screenshot

```
[⠋] Pages: 1234 | Saved: 1180 | Dups: 54 | Errors: 0 | Queue: 23 | Elapsed: 05:32 | Speed: 0.5s
Current: ...example.com/docs/advanced/configuration#authentication
Fetching: https://example.com/docs/setup
  Saved: docs-md/setup.md
  Queued: https://example.com/docs/install
Fetching: https://example.com/docs/install
  DUPLICATE body: https://example.com/docs/install → same as docs-md/setup.md
q:quit  p:pause  +:faster  -:slower  ↑↓:scroll
```

### Troubleshooting TUI

**Terminal Issues:**
- If terminal appears broken after crash, run: `reset`
- Ensure terminal supports Unicode (for spinner animation)
- Minimum terminal size: 1 line (but 10+ lines recommended for full view)

**Performance:**
- TUI updates at ~10 Hz (every 100ms)
- No significant overhead on crawler performance
- Safe to use on long-running crawls (hours+)

## Content Deduplication

Skip saving duplicate content to avoid redundant files:

```bash
docs2md -s https://docs.example.com/ --dedupe
```

**How it works:**
- Computes SHA256 hash of markdown body (excluding frontmatter)
- First occurrence is saved normally
- Subsequent pages with identical content are skipped
- Duplicates counter incremented in stats/logs

**Use cases:**
- Documentation sites with mirrors/aliases
- Sites with "print" versions of pages
- Multi-language sites with untranslated pages

**Deduplication scope:**
- `--dedupe-scope body` (default): Only markdown body (recommended)

## Configuration

Configuration can be provided via:

1. **CLI arguments** (highest priority)
2. **Environment variables**
3. **Config file** (`docs2md.toml`)
4. **Built-in defaults** (lowest priority)

### Config File

Create `docs2md.toml` in your working directory or `~/.config/docs2md/`:

```toml
[docs2md]
start_url = "https://docs.example.com/"
output = "my-docs"
tags = ["docs", "reference"]
delay = 0.5
verbose = true
ui_mode = "curses"
dedupe = true
dedupe_scope = "body"
```

### Environment Variables

| Variable | Description |
|----------|-------------|
| `DOCS2MD_START_URL` | Starting URL |
| `DOCS2MD_BASE_URL` | Base URL constraint |
| `DOCS2MD_OUTPUT` | Output directory |
| `DOCS2MD_TAGS` | Comma-separated tags |
| `DOCS2MD_RESTRICT_PREFIX` | Path prefix filter |
| `DOCS2MD_DELAY` | Request delay (seconds) |
| `DOCS2MD_MAX_PAGES` | Max pages to process |
| `DOCS2MD_NO_FRONTMATTER` | Disable frontmatter ("1" or "true") |
| `DOCS2MD_USER_AGENT` | Custom User-Agent |
| `DOCS2MD_VERBOSE` | Enable verbose mode ("1" or "true") |
| `DOCS2MD_UI_MODE` | UI mode ("plain" or "curses") |
| `DOCS2MD_DEDUPE` | Enable deduplication ("1" or "true") |
| `DOCS2MD_DEDUPE_SCOPE` | Deduplication scope ("body") |

## Development

Install dev dependencies:

```bash
pip install -e ".[dev]"
```

Run checks:

- `make format` - Format code with Black
- `make lint` - Lint with Ruff
- `make typecheck` - Type check with mypy
- `make test` - Run tests with pytest (tests are in `tests/`)
- `make check` - Run all checks (format check, lint, typecheck)

## Requirements

- Python 3.9+
- requests
- beautifulsoup4
- markdownify
- tomli (Python < 3.11 only)

## Limitations

- Designed for static HTML documentation sites
- Does not execute JavaScript (no headless browser)
- Does not download images or rewrite internal links

## License

MIT
