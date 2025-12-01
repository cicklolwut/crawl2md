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

- Python 3.8+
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
