"""
Curses-based Terminal User Interface for docs2md crawler.

Provides real-time monitoring and control of documentation crawls through
an interactive terminal interface with adaptive layout, pause/resume,
speed control, and crash handling.
"""

import curses
import select
import sys
import threading
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .config import Config
from .crawler import CrawlStats, LogEntry, LogType, QueueEntry, QueueStatus


# ============================================================================
# Helper Functions
# ============================================================================

import re
from urllib.parse import urlparse

# Prefix like "Saved: ", "Fetching: ", "Queued: " (with optional leading spaces)
_PREFIX_RE = re.compile(r"^(\s*[A-Za-z]+:\s+)")

# Learned at runtime from the first URLs/paths we see
_LOG_BASE_URL: str | None = None     # e.g. "http://dnd2024.wikidot.com"
_LOG_HOST: str | None = None         # e.g. "dnd2024.wikidot.com"
_LOG_OUTPUT_DIR: str | None = None   # e.g. "/home/user/scraper-output"


def _split_log_prefix(line: str) -> tuple[str, str]:
    """Split a log line into (prefix, rest), where prefix includes the label."""
    m = _PREFIX_RE.match(line)
    if not m:
        return "", line
    prefix = m.group(1)
    rest = line[m.end() :]
    return prefix, rest


def _reformat_log_prefix(prefix: str) -> str:
    """Reformat log prefix for consistent alignment.

    Converts:
        "Fetching: " -> " Fetching  "
        "  Saved: "  -> " Saved     "
        "  Skipped: " -> " Skipped   "
        "  Queued: "  -> " Queued    "

    All prefixes are aligned to the same width for visual consistency.
    Format: 1-space padding on left, log type, padding to align to width of longest type.

    Args:
        prefix: Original prefix with optional leading spaces and trailing ": "

    Returns:
        Reformatted prefix with consistent alignment (11 chars total)
    """
    if not prefix:
        return prefix

    # Extract just the word (strip leading spaces and trailing ": ")
    word = prefix.strip().rstrip(':').strip()

    if not word:
        return prefix

    # Format with 1-space left padding and right-pad to width of "Fetching" + 2 spaces
    # " Fetching  " = 1 + 8 + 2 = 11 chars total
    return f" {word:<9}"


def _normalize_log_rest(rest: str, show_full_urls: bool = False) -> str:
    """
    Remove base URL / base output directory from the 'rest' of a log line.

    Rules:
      - For HTTP(S) URLs, drop "scheme://host" and keep "/path[?query]" (unless show_full_urls=True).
      - For filesystem paths, strip the output directory prefix.
      - Fallback: keep only the last few path components so the tail is visible.

    Args:
        rest: The part of the log line after the prefix
        show_full_urls: If True, keep full URLs; if False, strip base URL
    """
    global _LOG_BASE_URL, _LOG_HOST, _LOG_OUTPUT_DIR

    s = rest.strip()

    # HTTP(S) URL – strip scheme+host (unless show_full_urls is True)
    if s.startswith(("http://", "https://")):
        try:
            parsed = urlparse(s)
        except Exception:
            return s
        if parsed.scheme and parsed.netloc:
            if _LOG_BASE_URL is None:
                _LOG_BASE_URL = f"{parsed.scheme}://{parsed.netloc}"
                _LOG_HOST = parsed.netloc

            # If show_full_urls is True, return the full URL
            if show_full_urls:
                return s

            # Otherwise, strip to just the path
            path = parsed.path or "/"
            if parsed.query:
                path += "?" + parsed.query
            return path or "/"

    # Filesystem path – strip output directory if present
    if _LOG_OUTPUT_DIR and s.startswith(_LOG_OUTPUT_DIR):
        # Strip output dir and return relative path
        remainder = s[len(_LOG_OUTPUT_DIR):]
        # Ensure it starts with /
        if remainder and not remainder.startswith("/"):
            remainder = "/" + remainder
        return remainder or "/"

    # Filesystem path containing the host – strip everything before host
    if _LOG_HOST and _LOG_HOST in s:
        idx = s.index(_LOG_HOST)
        s2 = s[idx:]
        if not s2.startswith("/"):
            s2 = "/" + s2
        return s2

    # Generic filesystem-ish path – keep only the tail components
    if "/" in s:
        parts = [p for p in s.split("/") if p]
        if not parts:
            return s
        # keep last 3 components by default
        tail_parts = parts[-3:] if len(parts) > 3 else parts
        return "/" + "/".join(tail_parts)

    return s


def log_line_truncate_preserve_prefix(line: str, max_length: int, show_full_urls: bool = False) -> str:
    """
    Format a log line for display:

      - Keep the leading keyword prefix ("Saved: ", "Fetching: ", etc.).
      - Strip base URL / base output directory from the rest (unless show_full_urls=True).
      - Always prepend "..." when normalized to show path was stripped.
      - Left-truncate the *rest* while preserving the prefix.

    Example (max_length=30):
        "Saved: /home/me/out/site/spell/illusion.md"
            -> "Saved: .../spell/illusion.md"

    Args:
        line: The log line to format
        max_length: Maximum length of the output
        show_full_urls: If True, keep full URLs; if False, strip base URL
    """
    if max_length <= 0:
        return ""

    prefix, rest = _split_log_prefix(line)
    prefix = _reformat_log_prefix(prefix)  # Align for consistent display
    original_rest = rest
    rest = _normalize_log_rest(rest, show_full_urls)

    # If normalized (content was stripped), prepend "..." to indicate stripping
    was_normalized = rest != original_rest
    if was_normalized and not rest.startswith("..."):
        rest = "..." + rest

    base = prefix + rest

    if len(base) <= max_length:
        return base

    # If there's almost no room after the prefix, just hard-cut
    if max_length <= len(prefix) + 4:
        return base[:max_length]

    # prefix + "..." + tail(rest)
    # If already has "...", account for it
    if rest.startswith("..."):
        remaining = max_length - len(prefix) - 3
        tail = rest[3:]  # Skip existing "..."
        if len(tail) > remaining:
            tail = tail[-remaining:]
        return prefix + "..." + tail
    else:
        remaining = max_length - len(prefix) - 3
        tail = rest[-remaining:] if remaining > 0 else ""
        return prefix + "..." + tail


def format_queue_url(url: str, max_length: int) -> str:
    """
    Format a queue URL/path, stripping base URL and output dir
    and left-truncating as needed.
    """
    if max_length <= 0:
        return ""
    rest = _normalize_log_rest(url)
    base = rest
    if len(base) <= max_length:
        return base
    # simple left-truncation with "..."
    if max_length <= 3:
        return base[-max_length:]
    return "..." + base[-(max_length - 3) :]

def strip_base_url(url: str, base: str) -> str:
    """
    Remove the base URL (scheme+domain) from a URL.
    Example:
        base = "http://dnd2024.wikidot.com"
        url  = "http://dnd2024.wikidot.com/spell/illusion"
        -> "/spell/illusion"
    """
    if url.startswith(base):
        return url[len(base):] or "/"
    return url


def contract_home_dir(path: str) -> str:
    """
    Replace home directory with ~ in a path.
    Example:
        "/home/user/scraper-output" -> "~/scraper-output"

    Args:
        path: Path to contract

    Returns:
        Path with home directory replaced by ~
    """
    from pathlib import Path
    try:
        home = str(Path.home())
        if path.startswith(home):
            return "~" + path[len(home):]
    except Exception:
        pass  # If we can't get home dir, just return original
    return path


def _format_meta_line(label: str, value: str) -> str:
    """Format a metadata line with aligned labels.

    Converts:
        "URL", "http://..." -> " URL      http://..."
        "Pages", "42"       -> " Pages    42"
        "Output", "~/dir"   -> " Output   ~/dir"

    All labels are aligned to the same width for visual consistency.
    Format: 1-space padding on left, label, padding to align to width of longest label.

    Args:
        label: Label text (e.g., "URL", "Pages", "Output")
        value: Value text to display after label

    Returns:
        Formatted string with consistent alignment (9 chars for label column)
    """
    # Format with 1-space left padding and right-pad to width of "Output" + 2 spaces
    # " Output   " = 1 + 6 + 2 = 9 chars total for label column
    return f" {label:<8}{value}"

def format_error_line(error_msg: str, show_full_urls: bool = False) -> str:
    """Format error message with type and normalized path.

    Converts: "404: http://example.com/path/to/page"
    To:       " [404]  /path/to/page"

    All error types are aligned to the same width for visual consistency.
    Format: 1-space padding on left, [error type], padding to align to width of longest type.

    Args:
        error_msg: Raw error message from crawler
        show_full_urls: If True, show full URLs; if False, normalize paths

    Returns:
        Formatted error with aligned bracket prefix and normalized path
    """
    # Split on first colon to get error type and URL
    if ": " in error_msg:
        error_type, url = error_msg.split(": ", 1)
        # Normalize the URL path (or keep full if requested)
        normalized_path = _normalize_log_rest(url.strip(), show_full_urls)
        # Format with 1-space left padding and align brackets to width of "[CONN]" + 1 space
        # " [CONN] " = 1 + 6 + 1 = 8 chars total for error column
        error_label = f"[{error_type.strip()}]"
        return f" {error_label:<7}{normalized_path}"
    # Fallback if format doesn't match
    return error_msg


def get_error_entries(stats: CrawlStats) -> List:
    """Get error log entries from pre-filtered list (O(1) access).

    Args:
        stats: CrawlStats object with error_logs list

    Returns:
        List of LogEntry objects for errors
    """
    return stats.error_logs


def get_main_log_lines(stats: CrawlStats) -> List[str]:
    """Get main log lines from pre-filtered list (O(1) access).

    Main logs include: FETCH, SAVE, SKIP, INFO
    Excludes: ERROR (in errors window), QUEUE (in queue window)

    Args:
        stats: CrawlStats object with main_logs list

    Returns:
        List of message strings for main log display
    """
    return [str(entry) for entry in stats.main_logs]


def truncate_string(text: str, max_length: int, suffix: str = "...") -> str:
    """
    Truncate a string to fit within a maximum length.

    Args:
        text: String to truncate
        max_length: Maximum length (including suffix)
        suffix: Suffix to append if truncated (default: "...")

    Returns:
        Truncated string with suffix if needed, original if fits

    Examples:
        truncate_string("Hello World", 8) -> "Hello..."
        truncate_string("Hi", 10) -> "Hi"
    """
    if len(text) <= max_length:
        return text
    if max_length <= len(suffix):
        return text[:max_length]
    return text[: max_length - len(suffix)] + suffix


# ============================================================================
# Layout Geometry System
# ============================================================================


@dataclass
class Rect:
    """
    Represents a rectangular region in the terminal using inclusive coordinates.

    Attributes:
        y0: Top row (inclusive)
        x0: Left column (inclusive)
        y1: Bottom row (inclusive)
        x1: Right column (inclusive)

    Example:
        Rect(y0=0, x0=0, y1=2, x1=9) represents a 3-row by 10-column region:
        - Rows: 0, 1, 2 (3 rows total)
        - Columns: 0, 1, 2, ..., 9 (10 columns total)
    """
    y0: int
    x0: int
    y1: int
    x1: int


def rect_height(r: Rect) -> int:
    """
    Calculate the height of a rectangle (number of rows).

    Args:
        r: Rectangle to measure

    Returns:
        Height in rows (always >= 1 for valid rectangles)

    Example:
        rect_height(Rect(y0=5, x0=0, y1=9, x1=10)) -> 5
        (rows 5, 6, 7, 8, 9)
    """
    return r.y1 - r.y0 + 1


def rect_width(r: Rect) -> int:
    """
    Calculate the width of a rectangle (number of columns).

    Args:
        r: Rectangle to measure

    Returns:
        Width in columns (always >= 1 for valid rectangles)

    Example:
        rect_width(Rect(y0=0, x0=5, y1=10, x1=14)) -> 10
        (columns 5, 6, 7, 8, 9, 10, 11, 12, 13, 14)
    """
    return r.x1 - r.x0 + 1


def is_wide_layout(height: int, width: int) -> bool:
    """
    Determine if the terminal aspect ratio calls for a wide layout.

    Wide layout is used when the terminal is significantly wider than it is
    tall, allowing side-by-side panels for better space utilization.

    Args:
        height: Terminal height in rows
        width: Terminal width in columns

    Returns:
        True if wide layout should be used (width > height * 1.5),
        False for narrow/square layout

    Examples:
        is_wide_layout(40, 80) -> True (80 > 40*1.5=60)
        is_wide_layout(50, 80) -> False (80 <= 50*1.5=75)
        is_wide_layout(24, 80) -> True (80 > 24*1.5=36)
    """
    return width > height * 1.5


def draw_window_with_border(win: "curses.window", label: str, count: int | None = None) -> Tuple[int, int]:
    """
    Draw a bordered window with a top-right label.

    This function draws a box border around the window and places a label
    at the top-right corner of the border. If a count is provided, it's
    appended to the label as ": {count}".

    Args:
        win: Curses window to draw border on
        label: Label text to display (e.g., "Meta", "Errors", "Queue", "Log")
        count: Optional count to display after label (e.g., error count, queue size)

    Returns:
        Tuple of (inner_y0, inner_x0): coordinates where content should start
        (1 row down and 1 column right from the border)

    Raises:
        curses.error: When window is too small to draw border or label

    Examples:
        # Draw window with simple label
        inner_y, inner_x = draw_window_with_border(win, "Meta")

        # Draw window with count
        inner_y, inner_x = draw_window_with_border(win, "Errors", 5)
        # Label displays as " Errors: 5 "
    """
    try:
        height, width = win.getmaxyx()

        # Skip drawing if window is too small
        if height < 3 or width < 4:
            # Return minimal valid coordinates
            return (0, 0)

        # Draw border
        win.box()

        # Build label with optional count
        if count is not None:
            label_text = f" {label}: {count} "
        else:
            label_text = f" {label} "

        # Truncate label if needed (leave room for right border)
        max_label_len = width - 2
        if len(label_text) > max_label_len:
            # Truncate with ellipsis
            label_text = label_text[: max_label_len - 1] + "…"

        # Position label at top-right of border
        label_x = width - len(label_text) - 1
        if label_x < 1:
            label_x = 1  # Fallback if label too long

        # Draw label at top border
        win.addstr(0, label_x, label_text, curses.A_BOLD)

        # Return inner content area coordinates
        return (1, 1)

    except curses.error:
        # Window too small or other error, return safe defaults
        return (0, 0)


def compute_layout(height: int, width: int) -> Tuple[Dict[str, Rect], int]:
    """
    Compute window layout based on terminal dimensions.

    This function implements two adaptive layout modes:

    NARROW/SQUARE LAYOUT (width <= height * 1.2):
    ┌─────────────────────────────┐
    │ meta      │ errors          │  <- Top band (3 rows)
    ├─────────────────────────────┤
    │ queue                       │  <- Middle band (1/3 remaining)
    ├─────────────────────────────┤
    │ log                         │  <- Bottom band (2/3 remaining)
    ├─────────────────────────────┤
    │ help                        │  <- Help line (1 row)
    └─────────────────────────────┘

    WIDE LAYOUT (width > height * 1.2):
    ┌─────────────────────────────┐
    │ meta      │ errors          │  <- Top band (3 rows)
    ├──────────────┬──────────────┤
    │ queue        │ log          │  <- Lower band (remaining rows)
    ├──────────────┴──────────────┤
    │ help                        │  <- Help line (1 row)
    └─────────────────────────────┘

    Coordinate System:
    - All coordinates are inclusive: Rect(y0=0, x0=0, y1=2, x1=9) is 3×10
    - Terminal uses 0-based indexing
    - Height and width are the terminal dimensions from stdscr.getmaxyx()

    Edge Case Handling:
    - Terminals smaller than 10 rows or 20 columns get minimal layouts
    - All rectangles are guaranteed to have positive dimensions
    - Coordinates are clamped to valid ranges

    Args:
        height: Terminal height in rows
        width: Terminal width in columns

    Returns:
        Tuple of:
        - Dictionary mapping window names to Rect objects:
          - "meta": Metadata panel (top-left)
          - "errors": Error summary panel (top-right)
          - "queue": Queue status panel
          - "log": Log output panel
        - Help line y-coordinate (always height - 1)

    Examples:
        # Narrow terminal (40 rows × 80 cols)
        rects, help_y = compute_layout(40, 80)
        # meta: Rect(0, 0, 2, 39)  - 3 rows × 40 cols
        # errors: Rect(0, 40, 2, 79) - 3 rows × 40 cols
        # queue: Rect(3, 0, 14, 79) - 12 rows × 80 cols
        # log: Rect(15, 0, 38, 79) - 24 rows × 80 cols
        # help_y: 39

        # Wide terminal (30 rows × 120 cols)
        rects, help_y = compute_layout(30, 120)
        # meta: Rect(0, 0, 2, 59)  - 3 rows × 60 cols
        # errors: Rect(0, 60, 2, 119) - 3 rows × 60 cols
        # queue: Rect(3, 0, 28, 59) - 26 rows × 60 cols
        # log: Rect(3, 60, 28, 119) - 26 rows × 60 cols
        # help_y: 29
    """
    # Handle minimum terminal size gracefully
    height = max(10, height)
    width = max(20, width)

    # Reserve bottom line for help
    help_y = height - 1
    available_height = height - 1  # Everything except help line

    # Calculate mid points for layout
    mid_y = available_height // 2
    mid_x = width // 2

    if is_wide_layout(height, width):
        # Wide layout:
        # ┌─────────┬─────────┐
        # │  Queue  │  Meta   │  Top half
        # │         ├─────────┤
        # │         │ Errors  │
        # ├─────────┴─────────┤
        # │    Log (full)     │  Bottom half
        # └───────────────────┘

        # Top left: Queue (occupies left half of top)
        queue_rect = Rect(
            y0=0,
            x0=0,
            y1=mid_y - 1,
            x1=mid_x - 1
        )

        # Top right top: Meta (needs ~9 rows: 7 content + 2 borders)
        meta_height = min(10, mid_y)  # At most 10 rows or half of top section
        meta_rect = Rect(
            y0=0,
            x0=mid_x,
            y1=meta_height - 1,
            x1=width - 1
        )

        # Top right bottom: Errors (rest of top right)
        errors_rect = Rect(
            y0=meta_height,
            x0=mid_x,
            y1=mid_y - 1,
            x1=width - 1
        )

        # Bottom: Log (full width)
        log_rect = Rect(
            y0=mid_y,
            x0=0,
            y1=available_height - 1,
            x1=width - 1
        )
    else:
        # Narrow layout: everything stacked vertically
        # Top band for meta and errors side-by-side
        top_band_height = min(max(10, available_height // 4), available_height // 3)
        top_band_y1 = top_band_height - 1

        meta_rect = Rect(
            y0=0,
            x0=0,
            y1=top_band_y1,
            x1=mid_x - 1
        )

        errors_rect = Rect(
            y0=0,
            x0=mid_x,
            y1=top_band_y1,
            x1=width - 1
        )

        # Remaining rows for queue and log stacked
        remaining_y0 = top_band_height
        remaining_y1 = available_height - 1
        remaining_height = remaining_y1 - remaining_y0 + 1

        queue_height = max(1, remaining_height // 3)
        queue_y1 = remaining_y0 + queue_height - 1

        queue_rect = Rect(
            y0=remaining_y0,
            x0=0,
            y1=queue_y1,
            x1=width - 1
        )

        log_rect = Rect(
            y0=queue_y1 + 1,
            x0=0,
            y1=remaining_y1,
            x1=width - 1
        )

    # Ensure all rectangles have positive dimensions
    rects = {
        "meta": meta_rect,
        "errors": errors_rect,
        "queue": queue_rect,
        "log": log_rect,
    }

    # Validate all rectangles (for debugging/safety)
    for name, rect in rects.items():
        assert rect_height(rect) >= 1, f"{name} has non-positive height"
        assert rect_width(rect) >= 1, f"{name} has non-positive width"
        assert 0 <= rect.y0 <= rect.y1 < height, f"{name} has invalid y coords"
        assert 0 <= rect.x0 <= rect.x1 < width, f"{name} has invalid x coords"

    return rects, help_y


# ============================================================================
# Window Drawing Functions
# ============================================================================


def draw_help_overlay(stdscr: "curses.window", height: int, width: int) -> None:
    """
    Draw a centered help overlay showing all keyboard controls.

    Args:
        stdscr: Curses window to draw in
        height: Terminal height in rows
        width: Terminal width in columns
    """
    # Define help content
    help_lines = [
        "Keyboard Controls",
        "",
        "Navigation:",
        "  \u2191/\u2193        Scroll log up/down by one line",
        "  PgUp/PgDn  Scroll log up/down by half page",
        "  Home       Jump to oldest logs",
        "  End        Jump to newest logs",
        "",
        "Mouse:",
        "  Wheel      Scroll log window",
        "",
        "Controls:",
        "  p          Pause/resume crawl",
        "  c          Re-center queue on current item",
        "  u          Toggle URL display (paths/full)",
        "  q          Quit (exit TUI)",
        "",
        "Help:",
        "  h          Toggle this help screen",
        "  Esc        Close this help screen",
        "",
        "After crawl finishes, press 'q' to exit",
    ]

    # Calculate box dimensions (centered)
    box_height = min(len(help_lines) + 4, height - 4)  # +4 for borders and padding
    box_width = min(62, width - 4)  # Leave margins

    # Calculate position (centered)
    start_y = max(0, (height - box_height) // 2)
    start_x = max(0, (width - box_width) // 2)

    try:
        # Draw box background (filled with spaces)
        for i in range(box_height):
            y_pos = start_y + i
            if 0 <= y_pos < height:
                try:
                    stdscr.addstr(y_pos, start_x, " " * box_width, curses.A_REVERSE)
                except curses.error:
                    pass

        # Draw border
        for i in range(box_height):
            y_pos = start_y + i
            if 0 <= y_pos < height:
                if i == 0 or i == box_height - 1:
                    # Top and bottom border
                    border = "+" + "-" * (box_width - 2) + "+"
                    try:
                        stdscr.addstr(y_pos, start_x, border, curses.A_REVERSE | curses.A_BOLD)
                    except curses.error:
                        pass
                else:
                    # Side borders
                    try:
                        stdscr.addstr(y_pos, start_x, "|", curses.A_REVERSE | curses.A_BOLD)
                        stdscr.addstr(y_pos, start_x + box_width - 1, "|", curses.A_REVERSE | curses.A_BOLD)
                    except curses.error:
                        pass

        # Draw help content
        content_start_y = start_y + 2
        content_width = box_width - 4  # Leave padding
        available_content_lines = box_height - 4

        for i, line in enumerate(help_lines[:available_content_lines]):
            y_pos = content_start_y + i
            if 0 <= y_pos < height:
                # Center title, left-align others
                if i == 0:  # Title
                    line_x = start_x + (box_width - len(line)) // 2
                    try:
                        stdscr.addstr(y_pos, line_x, line, curses.A_REVERSE | curses.A_BOLD)
                    except curses.error:
                        pass
                else:
                    # Truncate if needed
                    display_line = line[:content_width] if len(line) > content_width else line
                    line_x = start_x + 2
                    try:
                        stdscr.addstr(y_pos, line_x, display_line, curses.A_REVERSE)
                    except curses.error:
                        pass

    except curses.error:
        pass  # Terminal too small or other error


def draw_metadata_window(
    win: "curses.window",
    inner_y: int,
    inner_x: int,
    stats: CrawlStats,
    config: Config,
    is_paused: bool,
    crawl_done: bool,
) -> None:
    """
    Draw the metadata window with crawl statistics.

    Displays high-level information about the crawl:
    - Root URL (truncated if needed)
    - Pages crawled
    - Errors count
    - Queue size
    - Elapsed time
    - Pages per second rate
    - Status (Running/Paused/Finished)

    Args:
        win: Curses window to draw in
        inner_y: Y coordinate for first line of content
        inner_x: X coordinate for content start
        stats: CrawlStats object with current statistics
        config: Config object
        is_paused: Whether crawl is currently paused
        crawl_done: Whether crawl has finished
    """
    try:
        height, width = win.getmaxyx()
        max_line_width = width - inner_x - 1  # Leave room for right border

        if max_line_width < 10:
            return  # Window too narrow

        current_y = inner_y
        available_lines = height - inner_y - 1  # Leave room for bottom border

        # Calculate elapsed time (pause-aware)
        elapsed = stats.get_elapsed_time()

        # Calculate rate (pages per second)
        if elapsed > 0:
            rate = stats.pages_processed / elapsed
        else:
            rate = 0.0

        # Determine status
        if crawl_done:
            status = "Finished"
        elif is_paused:
            status = "Paused"
        else:
            status = "Running"

        # Build lines to display with aligned labels (9-char column)
        output_path = contract_home_dir(config.output or 'docs-md')
        lines = [
            _format_meta_line("URL", truncate_string(config.start_url or '(none)', max_line_width - 9)),
            _format_meta_line("Output", truncate_string(output_path, max_line_width - 9)),
            _format_meta_line("Pages", str(stats.pages_processed)),
            _format_meta_line("Errors", str(stats.error_count)),
            _format_meta_line("Queue", str(stats.queue_size)),
            _format_meta_line("Time", f"{elapsed:.1f}s"),
            _format_meta_line("Rate", f"{rate:.2f} p/s"),
            _format_meta_line("Status", status),
        ]

        # Draw lines
        for i, line in enumerate(lines):
            if i >= available_lines:
                break  # No more room
            try:
                truncated_line = truncate_string(line, max_line_width)
                win.addstr(current_y + i, inner_x, truncated_line)
            except curses.error:
                pass  # Line doesn't fit, skip

    except curses.error:
        pass  # Window too small


def draw_errors_window(
    win: "curses.window",
    inner_y: int,
    inner_x: int,
    stats: CrawlStats,
    scroll_offset: int = 0,
    show_full_urls: bool = False,
) -> int:
    """
    Draw the errors window with scrollable error messages.

    Displays a scrolling view of error log entries, with most recent
    errors at the bottom (like a log tail). Each error shows the error
    type and URL, followed by a source line if available.

    Args:
        win: Curses window to draw in
        inner_y: Y coordinate for first line of content
        inner_x: X coordinate for content start
        stats: CrawlStats object with log_entries
        scroll_offset: Scroll offset from bottom (0 = newest, >0 = scrolled up)
        show_full_urls: If True, show full URLs; if False, show normalized paths

    Returns:
        Total number of error lines available (including source lines)
    """
    try:
        height, width = win.getmaxyx()
        max_line_width = width - inner_x - 1  # Leave room for right border

        if max_line_width < 10:
            return 0  # Window too narrow

        available_lines = height - inner_y - 1  # Leave room for bottom border

        if available_lines <= 0:
            return 0  # No room for content

        # Get error entries from pre-filtered list (O(1))
        error_entries = get_error_entries(stats)

        if not error_entries:
            try:
                win.addstr(inner_y, inner_x, "(no errors)")
            except curses.error:
                pass
            return 0

        # Build display lines (each error may have 1-2 lines: error + optional source)
        display_lines = []
        for entry in error_entries:
            # Format main error line
            error_line = format_error_line(str(entry), show_full_urls)
            display_lines.append(error_line)

            # Add source line if available
            if entry.source_url:
                source_display = _normalize_log_rest(entry.source_url, show_full_urls)
                # Align with URL column (8 chars for error label, then "src: ")
                source_line = "         src: " + source_display
                display_lines.append(source_line)

        total_lines = len(display_lines)

        # Calculate which lines to show based on scroll offset
        newest_index = total_lines - 1
        oldest_visible_index = max(0, newest_index - scroll_offset - available_lines + 1)
        newest_visible_index = newest_index - scroll_offset

        lines_to_show = display_lines[oldest_visible_index : newest_visible_index + 1]

        # Draw lines with strict bounds checking
        current_y = inner_y
        for i, line in enumerate(lines_to_show):
            # Check both iteration limit and absolute position within content area
            if i >= available_lines or current_y >= inner_y + available_lines:
                break
            try:
                # Sanitize: replace newlines and control chars with spaces
                sanitized_line = line.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
                truncated_line = truncate_string(sanitized_line, max_line_width)
                # Use addnstr to strictly limit characters written
                win.addnstr(current_y, inner_x, truncated_line, max_line_width)
                current_y += 1
            except curses.error:
                pass  # Line doesn't fit, skip

        return total_lines

    except curses.error:
        return 0  # Window too small


def draw_main_log_window(
    win: "curses.window",
    inner_y: int,
    inner_x: int,
    filtered_log_lines: list[str],
    scroll_offset: int,
    visible_log_height: int,
    show_full_urls: bool = False,
) -> None:
    """
    Draw the main log window with scrollable log lines.

    Args:
        win: Curses window
        inner_y: Y coordinate for first line of content
        inner_x: X coordinate for content start
        filtered_log_lines: Pre-filtered log lines for the main log
        scroll_offset: Current scroll offset from newest line (0 = bottom)
        visible_log_height: Number of visible log lines in the window
        show_full_urls: If True, show full URLs; if False, show only paths
    """
    try:
        height, width = win.getmaxyx()
        max_line_width = width - inner_x - 1

        # Very narrow window / no space
        if max_line_width < 10 or visible_log_height <= 0:
            return

        total_lines = len(filtered_log_lines)

        if total_lines == 0:
            # Nothing to show
            try:
                win.addstr(inner_y, inner_x, "(no log entries yet)")
            except curses.error:
                pass
            return

        # Clamp scroll_offset in case caller forgot
        max_scroll_offset = max(0, total_lines - visible_log_height)
        scroll_offset = max(0, min(scroll_offset, max_scroll_offset))

        # Determine slice of lines to render
        newest_index = total_lines - 1
        oldest_visible_index = max(
            0,
            newest_index - scroll_offset - visible_log_height + 1,
        )
        newest_visible_index = newest_index - scroll_offset

        lines_to_show = filtered_log_lines[
            oldest_visible_index : newest_visible_index + 1
        ]

        current_y = inner_y
        for line in lines_to_show:
            # Check bounds to prevent writing beyond content area
            if current_y >= inner_y + visible_log_height:
                break
            try:
                display = log_line_truncate_preserve_prefix(line, max_line_width, show_full_urls)
                # Sanitize and use addnstr to prevent overflow
                sanitized = display.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
                win.addnstr(current_y, inner_x, sanitized, max_line_width)
                current_y += 1
            except curses.error:
                # Skip if it doesn't fit
                continue

    except curses.error:
        # Window too small, nothing to do
        return


def draw_queue_window(
    win: "curses.window",
    inner_y: int,
    inner_x: int,
    stats: CrawlStats,
    scroll_offset: int = 0,
    auto_center: bool = True,
    prev_processing_idx: int = -1,
) -> Tuple[int, int]:
    """
    Draw the queue window with status indicators and auto-centering.

    Displays queue history with status:
    - ✓ (completed) - greyed out
    - ✗ (error) - red
    - ▶ (processing) - highlighted, auto-centered
    - · (queued) - normal

    Args:
        win: Curses window to draw in
        inner_y: Y coordinate for first line of content
        inner_x: X coordinate for content start
        stats: CrawlStats object with queue_history
        scroll_offset: Manual scroll offset (overrides auto-center)
        auto_center: If True, auto-center on processing item
        prev_processing_idx: Previous processing index for stable positioning

    Returns:
        Tuple of (total_entries, processing_index)
    """
    try:
        height, width = win.getmaxyx()
        max_line_width = width - inner_x - 1  # Leave room for right border

        if max_line_width < 10:
            return 0, -1  # Window too narrow

        available_lines = height - inner_y - 1  # Leave room for bottom border

        if available_lines <= 0:
            return 0, -1  # No room for content

        # Check if queue history is empty
        if not stats.queue_history:
            try:
                win.addstr(inner_y, inner_x, "No queue entries yet")
            except curses.error:
                pass
            return 0, -1

        total_entries = len(stats.queue_history)

        # Get processing index from cached value (O(1) instead of O(n) search)
        processing_index = stats.processing_index

        # Calculate visible range with hysteresis for stable positioning
        if auto_center:
            if processing_index >= 0:
                # Check if we should recenter (hysteresis logic)
                should_recenter = False

                if prev_processing_idx == -1:
                    # First time seeing a processing item, center it
                    should_recenter = True
                elif processing_index != prev_processing_idx:
                    # Processing index changed
                    # Calculate current visible range based on previous position
                    center_offset = available_lines // 2
                    prev_start_idx = max(0, prev_processing_idx - center_offset)
                    prev_end_idx = min(total_entries, prev_start_idx + available_lines)
                    if prev_end_idx == total_entries:
                        prev_start_idx = max(0, prev_end_idx - available_lines)

                    # Only recenter if new processing item would be out of view
                    if processing_index < prev_start_idx or processing_index >= prev_end_idx:
                        should_recenter = True

                if should_recenter:
                    # Center on processing item
                    center_offset = available_lines // 2
                    start_idx = max(0, processing_index - center_offset)
                    end_idx = min(total_entries, start_idx + available_lines)
                    if end_idx == total_entries:
                        start_idx = max(0, end_idx - available_lines)
                else:
                    # Keep stable position from previous frame
                    center_offset = available_lines // 2
                    start_idx = max(0, prev_processing_idx - center_offset)
                    end_idx = min(total_entries, start_idx + available_lines)
                    if end_idx == total_entries:
                        start_idx = max(0, end_idx - available_lines)
            else:
                # No processing item - center on first queued item (same as processing)
                first_queued = -1
                for i, entry in enumerate(stats.queue_history):
                    if entry.status == QueueStatus.QUEUED:
                        first_queued = i
                        break
                if first_queued >= 0:
                    # Center on first queued item to prevent jumping when processing completes
                    center_offset = available_lines // 2
                    start_idx = max(0, first_queued - center_offset)
                    end_idx = min(total_entries, start_idx + available_lines)
                    if end_idx == total_entries:
                        start_idx = max(0, end_idx - available_lines)
                else:
                    # No queued items, show from end (most recent)
                    start_idx = max(0, total_entries - available_lines)
                    end_idx = total_entries
        else:
            # Manual scroll mode (scroll_offset is from top, like traditional scrolling)
            start_idx = min(scroll_offset, max(0, total_entries - available_lines))
            end_idx = min(total_entries, start_idx + available_lines)

        entries_to_show = stats.queue_history[start_idx:end_idx]

        # Status symbols
        symbols = {
            QueueStatus.COMPLETED: "✓",
            QueueStatus.ERROR: "✗",
            QueueStatus.PROCESSING: "▶",
            QueueStatus.QUEUED: "·",
        }

        # Draw entries
        current_y = inner_y
        for entry in entries_to_show:
            if current_y >= inner_y + available_lines:
                break

            symbol = symbols.get(entry.status, "?")
            url_display = format_queue_url(entry.url, max_line_width - 3)
            line = f"{symbol} {url_display}"
            # Sanitize to remove newlines/control chars
            line = line.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')

            try:
                # Apply color/attributes based on status - use addnstr to prevent overflow
                if entry.status == QueueStatus.COMPLETED:
                    # Greyed out
                    win.addnstr(current_y, inner_x, line, max_line_width, curses.A_DIM)
                elif entry.status == QueueStatus.ERROR:
                    # Red if colors available
                    if curses.has_colors():
                        win.addnstr(current_y, inner_x, line, max_line_width, curses.color_pair(3))
                    else:
                        win.addnstr(current_y, inner_x, line, max_line_width, curses.A_BOLD)
                elif entry.status == QueueStatus.PROCESSING:
                    # Highlighted/bold
                    if curses.has_colors():
                        win.addnstr(current_y, inner_x, line, max_line_width, curses.color_pair(2) | curses.A_BOLD)
                    else:
                        win.addnstr(current_y, inner_x, line, max_line_width, curses.A_REVERSE)
                else:  # QUEUED
                    # Normal
                    win.addnstr(current_y, inner_x, line, max_line_width)

                current_y += 1
            except curses.error:
                pass

        return total_entries, processing_index

    except curses.error:
        return 0, -1  # Window too small


def run_tui(config: Config, stats: CrawlStats, crawler_thread: threading.Thread) -> None:
    """
    Run curses TUI in main thread, monitoring crawler in background thread.

    Args:
        config: Configuration object (contains delay, which may be modified)
        stats: Shared stats object updated by crawler thread
        crawler_thread: Background thread running the crawler

    Returns:
        None (blocks until user quits or crawler finishes)
    """
    import sys
    import os

    original_delay = config.delay

    # Redirect stderr to /dev/null to prevent crawler print statements from corrupting TUI
    original_stderr = sys.stderr
    try:
        sys.stderr = open(os.devnull, 'w')
        curses.wrapper(lambda stdscr: _tui_loop(stdscr, config, stats, crawler_thread))
    finally:
        # Restore stderr
        sys.stderr.close()
        sys.stderr = original_stderr

        # After TUI exits, check for speed persistence
        if config.delay != original_delay:
            _prompt_save_delay(config, original_delay)


def _tui_loop(
    stdscr: "curses.window",
    config: Config,
    stats: CrawlStats,
    crawler_thread: threading.Thread,
) -> None:
    """
    Main TUI loop (runs in main thread).

    Args:
        stdscr: Curses window object
        config: Configuration object
        stats: Shared stats object
        crawler_thread: Background thread running crawler
    """
    stdscr.nodelay(True)  # Non-blocking input
    curses.curs_set(0)  # Hide cursor
    stdscr.keypad(True)  # Enable special keys

    # Enable mouse support for scroll wheel
    try:
        curses.mousemask(curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION)
    except:
        pass  # Mouse support optional

    # Set output directory for log path normalization
    global _LOG_OUTPUT_DIR
    if config.output:
        # Expand to absolute path for reliable matching
        from pathlib import Path
        _LOG_OUTPUT_DIR = str(Path(config.output).expanduser().resolve())

    # Initialize color pairs if colors are available
    if curses.has_colors():
        curses.start_color()
        curses.init_pair(1, curses.COLOR_GREEN, curses.COLOR_BLACK)
        curses.init_pair(2, curses.COLOR_YELLOW, curses.COLOR_BLACK)
        curses.init_pair(3, curses.COLOR_RED, curses.COLOR_BLACK)
        curses.init_pair(4, curses.COLOR_CYAN, curses.COLOR_BLACK)

    # Scroll state for each window
    scroll_offset_log = 0
    scroll_offset_errors = 0
    scroll_offset_queue = 0
    auto_scroll = True  # Start with auto-scroll enabled for log window
    auto_center_queue = True  # Start with auto-center enabled for queue window
    prev_processing_idx = -1  # Track previous processing index for stable auto-center
    spinner_frame = 0
    spinner_frames = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"

    # Track previous terminal size for resize detection
    prev_height, prev_width = stdscr.getmaxyx()

    # Window objects (created on first iteration and on resize)
    windows = None
    rects = None

    # Track last processed log index for error filtering
    last_log_index = 0
    max_error_lines = 100  # Keep last 100 errors

    # Phase 5: Help overlay and completion state
    show_help_overlay = False
    user_requested_exit = False
    crawl_done = False

    # URL display toggle (False = show paths only, True = show full URLs)
    show_full_urls = False

    # Track if we need to redraw (for performance)
    needs_redraw = True

    while not user_requested_exit:
        # 1. Check for new log entries to trigger redraw
        current_log_count = len(stats.log_entries)
        if current_log_count > last_log_index:
            # New logs arrived, trigger redraw
            last_log_index = current_log_count
            needs_redraw = True  # New data arrived, redraw

        # 2. Determine crawl state
        # Check if crawler has finished (thread is dead and no error)
        if not crawler_thread.is_alive() and stats.crawler_error is None:
            crawl_done = True

        # Also consider finished if stop was requested and thread is dead
        if stats.stop_requested and not crawler_thread.is_alive():
            crawl_done = True

        is_paused = stats.paused

        # 3. Check for crash (immediate exit)
        if stats.crawler_error is not None:
            # Crawler crashed, but stay in TUI to show error panel
            # User can press 'q' to exit
            pass

        # 4. Get terminal size
        try:
            height, width = stdscr.getmaxyx()
        except curses.error:
            # Terminal resize in progress, skip this iteration
            time.sleep(0.1)
            continue

        # 5. Detect terminal resize and recreate windows
        if windows is None or height != prev_height or width != prev_width:
            prev_height, prev_width = height, width

            # Clear screen on resize
            stdscr.clear()

            # Compute layout
            rects, help_y = compute_layout(height, width)

            # Create subwindows for each panel
            try:
                windows = {
                    "meta": stdscr.subwin(
                        rect_height(rects["meta"]),
                        rect_width(rects["meta"]),
                        rects["meta"].y0,
                        rects["meta"].x0
                    ),
                    "errors": stdscr.subwin(
                        rect_height(rects["errors"]),
                        rect_width(rects["errors"]),
                        rects["errors"].y0,
                        rects["errors"].x0
                    ),
                    "queue": stdscr.subwin(
                        rect_height(rects["queue"]),
                        rect_width(rects["queue"]),
                        rects["queue"].y0,
                        rects["queue"].x0
                    ),
                    "log": stdscr.subwin(
                        rect_height(rects["log"]),
                        rect_width(rects["log"]),
                        rects["log"].y0,
                        rects["log"].x0
                    ),
                }

                # Reset all scroll offsets on resize to prevent out-of-bounds
                scroll_offset_log = 0
                scroll_offset_errors = 0
                scroll_offset_queue = 0
                auto_scroll = True
                # Don't reset prev_processing_idx - maintain queue position across resize
                needs_redraw = True
            except curses.error:
                # Terminal too small, skip this iteration
                time.sleep(0.1)
                continue

        # 6. Clear windows only if needed (on redraw)
        # Don't erase stdscr - it causes the help line to scroll up
        # Windows are subwindows of stdscr, so erasing them is sufficient
        if needs_redraw:
            for win in windows.values():
                try:
                    win.erase()  # Use erase() instead of clear() to avoid flicker
                except curses.error:
                    pass

        # 7. Get main log entries from pre-filtered list (O(1))
        filtered_log_lines = get_main_log_lines(stats)

        # Calculate visible log height based on Log window Rect
        if rects is not None:
            log_rect = rects["log"]
            log_window_height = rect_height(log_rect)
            # Subtract 2 for borders, get available lines for content
            visible_log_height = max(1, log_window_height - 2)
        else:
            visible_log_height = 10  # Fallback

        # Calculate max scroll offset for log window
        total_filtered_lines = len(filtered_log_lines)
        max_scroll_offset_log = max(0, total_filtered_lines - visible_log_height)

        # Clamp scroll offsets to valid ranges
        scroll_offset_log = max(0, min(scroll_offset_log, max_scroll_offset_log))

        # 8. Render each window with border and content
        try:
            # Meta window - now with real content
            meta_win = windows["meta"]
            inner_y, inner_x = draw_window_with_border(meta_win, "Meta", stats.pages_processed)
            draw_metadata_window(meta_win, inner_y, inner_x, stats, config, is_paused, crawl_done)

            # Errors window - scrollable
            errors_win = windows["errors"]
            error_count = stats.error_count
            inner_y, inner_x = draw_window_with_border(errors_win, "Errors", error_count)
            total_errors = draw_errors_window(errors_win, inner_y, inner_x, stats, scroll_offset_errors, show_full_urls)

            # Calculate max scroll for errors
            if rects is not None:
                errors_rect = rects["errors"]
                errors_height = rect_height(errors_rect)
                visible_errors_height = max(1, errors_height - 2)
                max_scroll_offset_errors = max(0, total_errors - visible_errors_height)
                scroll_offset_errors = max(0, min(scroll_offset_errors, max_scroll_offset_errors))

            # Queue window - scrollable with auto-center on processing item
            queue_win = windows["queue"]
            queue_size = stats.queue_size
            inner_y, inner_x = draw_window_with_border(queue_win, "Queue", queue_size)
            total_queue, processing_idx = draw_queue_window(
                queue_win, inner_y, inner_x, stats, scroll_offset_queue, auto_center_queue, prev_processing_idx
            )
            # Update previous processing index for next frame
            prev_processing_idx = processing_idx

            # Calculate max scroll for queue
            if rects is not None:
                queue_rect = rects["queue"]
                queue_height = rect_height(queue_rect)
                visible_queue_height = max(1, queue_height - 2)
                max_scroll_offset_queue = max(0, total_queue - visible_queue_height)
                # Only clamp if not auto-centering
                if not auto_center_queue:
                    scroll_offset_queue = max(0, min(scroll_offset_queue, max_scroll_offset_queue))

            # Log window - scrollable
            log_win = windows["log"]
            log_count = len(filtered_log_lines)
            inner_y, inner_x = draw_window_with_border(log_win, "Fetch", log_count)
            draw_main_log_window(
                log_win,
                inner_y,
                inner_x,
                filtered_log_lines,
                scroll_offset_log,
                visible_log_height,
                show_full_urls,
            )

        except curses.error:
            # Rendering error, skip
            pass

        # 9. Refresh all windows using double-buffering to eliminate flicker
        # Do this BEFORE drawing help line so help line is last thing written
        try:
            for win in windows.values():
                try:
                    win.noutrefresh()
                except curses.error:
                    pass
        except curses.error:
            pass

        # 10. Clear and render help line (after windows to prevent overwrite)
        try:
            # Clear the help line first
            stdscr.move(help_y, 0)
            stdscr.clrtoeol()

            help_text = "q:quit  p:pause  c:center  u:url  ↑/↓:scroll  h:help"
            if crawl_done:
                help_text += "  (finished - press q to exit)"

            if len(help_text) > width:
                help_text = help_text[: width - 3] + "..."

            if curses.has_colors():
                stdscr.addstr(help_y, 0, help_text, curses.color_pair(1))
            else:
                stdscr.addstr(help_y, 0, help_text, curses.A_REVERSE)
        except curses.error:
            pass

        # 11. Show error overlay if crawler crashed
        if stats.crawler_error is not None:
            try:
                _render_error_panel(stdscr, height, width, stats.crawler_error)
            except curses.error:
                pass

        # 12. Show help overlay if requested
        if show_help_overlay:
            try:
                draw_help_overlay(stdscr, height, width)
            except curses.error:
                pass

        # 13. Final screen update
        try:
            stdscr.noutrefresh()
            curses.doupdate()  # Single screen update to eliminate flicker
        except curses.error:
            pass

        # Reset redraw flag after successful render
        needs_redraw = False

        # 13. Handle keyboard input
        try:
            key = stdscr.getch()
            if key == ord("q") or key == ord("Q"):
                # Request exit - this will stop the crawler if still running
                user_requested_exit = True
                stats.stop_requested = True
            elif key == ord("h") or key == ord("H"):
                # Toggle help overlay
                show_help_overlay = not show_help_overlay
                needs_redraw = True
            elif key == 27:  # Esc key
                # Close help overlay if open
                if show_help_overlay:
                    show_help_overlay = False
                    needs_redraw = True
            elif key == ord("p") or key == ord("P"):
                # Only allow pause/resume if crawl is not done
                if not crawl_done:
                    if stats.paused:
                        # Resuming - add pause duration to total pause time
                        if stats.pause_start is not None:
                            stats.pause_time += time.time() - stats.pause_start
                            stats.pause_start = None
                    else:
                        # Pausing - record pause start time
                        stats.pause_start = time.time()
                    stats.paused = not stats.paused
                    needs_redraw = True
            elif key == ord("u") or key == ord("U"):
                # Toggle URL display (full URLs vs paths only)
                show_full_urls = not show_full_urls
                needs_redraw = True
            elif key == ord("c") or key == ord("C"):
                # Re-enable queue auto-center (useful after manual scrolling)
                auto_center_queue = True
                needs_redraw = True
            elif key == curses.KEY_UP:
                # Scroll log window up (into history)
                scroll_offset_log = min(scroll_offset_log + 1, max_scroll_offset_log)
                auto_scroll = False
                needs_redraw = True
            elif key == curses.KEY_DOWN:
                # Scroll log window down (toward recent)
                scroll_offset_log = max(scroll_offset_log - 1, 0)
                if scroll_offset_log == 0:
                    auto_scroll = True
                needs_redraw = True
            elif key == curses.KEY_PPAGE:  # Page Up
                # Scroll log window up by half a page
                scroll_step = max(1, visible_log_height // 2)
                scroll_offset_log = min(scroll_offset_log + scroll_step, max_scroll_offset_log)
                auto_scroll = False
                needs_redraw = True
            elif key == curses.KEY_NPAGE:  # Page Down
                # Scroll log window down by half a page
                scroll_step = max(1, visible_log_height // 2)
                scroll_offset_log = max(scroll_offset_log - scroll_step, 0)
                if scroll_offset_log == 0:
                    auto_scroll = True
                needs_redraw = True
            elif key == curses.KEY_HOME:
                # Jump log window to top (oldest logs)
                scroll_offset_log = max_scroll_offset_log
                auto_scroll = False
                needs_redraw = True
            elif key == curses.KEY_END:
                # Jump log window to bottom (newest logs)
                scroll_offset_log = 0
                auto_scroll = True
                needs_redraw = True
            elif key == curses.KEY_MOUSE:
                # Handle mouse events (scroll wheel) - route to appropriate window
                try:
                    _, mouse_x, mouse_y, _, button = curses.getmouse()

                    # Determine which window the mouse is in
                    in_errors = False
                    in_queue = False
                    in_log = False

                    if rects is not None:
                        # Check if mouse is in errors window
                        err_rect = rects["errors"]
                        if (err_rect.y0 <= mouse_y <= err_rect.y1 and
                            err_rect.x0 <= mouse_x <= err_rect.x1):
                            in_errors = True

                        # Check if mouse is in queue window
                        queue_rect = rects["queue"]
                        if (queue_rect.y0 <= mouse_y <= queue_rect.y1 and
                            queue_rect.x0 <= mouse_x <= queue_rect.x1):
                            in_queue = True

                        # Check if mouse is in log window
                        log_rect = rects["log"]
                        if (log_rect.y0 <= mouse_y <= log_rect.y1 and
                            log_rect.x0 <= mouse_x <= log_rect.x1):
                            in_log = True

                    # BUTTON4_PRESSED is scroll up (into history)
                    # On different systems, scroll down can be BUTTON5_PRESSED or 2097152
                    if button == curses.BUTTON4_PRESSED:  # Scroll wheel up
                        if in_errors:
                            scroll_offset_errors = min(scroll_offset_errors + 3, max_scroll_offset_errors)
                        elif in_queue:
                            auto_center_queue = False  # Disable auto-center on manual scroll
                            scroll_offset_queue = max(scroll_offset_queue - 3, 0)  # Scroll up = earlier items
                        elif in_log:
                            scroll_offset_log = min(scroll_offset_log + 3, max_scroll_offset_log)
                            auto_scroll = False
                        needs_redraw = True
                    elif button == 2097152 or button == getattr(curses, 'BUTTON5_PRESSED', 2097152):  # Scroll wheel down
                        if in_errors:
                            scroll_offset_errors = max(scroll_offset_errors - 3, 0)
                        elif in_queue:
                            auto_center_queue = False  # Disable auto-center on manual scroll
                            scroll_offset_queue = min(scroll_offset_queue + 3, max_scroll_offset_queue)  # Scroll down = later items
                        elif in_log:
                            scroll_offset_log = max(scroll_offset_log - 3, 0)
                            if scroll_offset_log == 0:
                                auto_scroll = True
                        needs_redraw = True
                except:
                    pass
        except:
            pass

        # 14. Update spinner (only if crawl not done)
        if not crawl_done:
            spinner_frame = (spinner_frame + 1) % len(spinner_frames)

        # 15. Sleep briefly to avoid CPU spinning
        time.sleep(0.1)


def _render_status_bar(
    stdscr: "curses.window",
    y: int,
    width: int,
    stats: CrawlStats,
    config: Config,
    spinner_char: str,
    warning: bool,
) -> None:
    """
    Render the status bar with metrics and spinner.

    Args:
        stdscr: Curses window
        y: Y position
        width: Terminal width
        stats: Stats object
        config: Config object
        spinner_char: Current spinner character
        warning: Whether to show small terminal warning
    """
    # Calculate elapsed time (pause-aware)
    elapsed = stats.get_elapsed_time()
    if elapsed < 3600:
        elapsed_str = time.strftime("%M:%S", time.gmtime(elapsed))
    else:
        elapsed_str = time.strftime("%H:%M:%S", time.gmtime(elapsed))

    # Build status line
    status = (
        f"[{spinner_char}] "
        f"Pages: {stats.pages_processed} | "
        f"Saved: {stats.files_saved} | "
        f"Dups: {stats.duplicates_skipped} | "
        f"Errors: {stats.error_count} | "
        f"Queue: {stats.queue_size} | "
        f"Elapsed: {elapsed_str} | "
        f"Speed: {config.delay:.1f}s"
    )

    if warning:
        status += " | terminal too small for full view; resize to enable logs"

    # Truncate to fit width
    if len(status) > width:
        status = status[: width - 3] + "..."

    try:
        if curses.has_colors():
            stdscr.addstr(y, 0, status, curses.color_pair(4) | curses.A_BOLD)
        else:
            stdscr.addstr(y, 0, status, curses.A_BOLD)
    except curses.error:
        pass


def _render_current_url(
    stdscr: "curses.window", y: int, width: int, stats: CrawlStats
) -> None:
    """
    Render the current URL line with left-truncation.

    Args:
        stdscr: Curses window
        y: Y position
        width: Terminal width
        stats: Stats object
    """
    prefix = "[PAUSED] " if stats.paused else ""
    current_url = stats.current_url or "(starting...)"

    label = f"{prefix}Current: "
    max_url_len = width - len(label)

    # Left-truncate long URLs
    if len(current_url) > max_url_len:
        display_url = "..." + current_url[-(max_url_len - 3) :]
    else:
        display_url = current_url

    line = label + display_url

    try:
        if stats.paused and curses.has_colors():
            stdscr.addstr(y, 0, line, curses.color_pair(2))
        else:
            stdscr.addstr(y, 0, line)
    except curses.error:
        pass


def _render_log_window(
    stdscr: "curses.window",
    start_y: int,
    end_y: int,
    width: int,
    stats: CrawlStats,
    scroll_offset: int,
) -> None:
    """
    Render the scrollable log window.

    Args:
        stdscr: Curses window
        start_y: Start Y position
        end_y: End Y position (exclusive)
        width: Terminal width
        stats: Stats object
        scroll_offset: Scroll offset from bottom
    """
    available_lines = end_y - start_y
    if available_lines <= 0:
        return

    # Get logs to display (most recent first, then reverse for display)
    total_logs = len(stats.log_entries)
    if total_logs == 0:
        try:
            stdscr.addstr(start_y, 0, "(no logs yet)")
        except curses.error:
            pass
        return

    # Calculate which logs to show
    # scroll_offset = 0 means show most recent logs
    # scroll_offset > 0 means scroll up into history
    start_idx = max(0, total_logs - available_lines - scroll_offset)
    end_idx = total_logs - scroll_offset

    logs_to_show = [str(entry) for entry in stats.log_entries[start_idx:end_idx]]

    # Render logs
    for i, log_line in enumerate(logs_to_show):
        if start_y + i >= end_y:
            break

        # Truncate line to fit width
        if len(log_line) > width:
            display_line = log_line[: width - 3] + "..."
        else:
            display_line = log_line

        try:
            stdscr.addstr(start_y + i, 0, display_line)
        except curses.error:
            pass


def _render_help_line(stdscr: "curses.window", y: int, width: int) -> None:
    """
    Render the help line with keyboard controls.

    Args:
        stdscr: Curses window
        y: Y position
        width: Terminal width
    """
    help_text = "q:quit  p:pause  +:faster  -:slower  ↑↓:scroll"

    if len(help_text) > width:
        help_text = help_text[: width - 3] + "..."

    try:
        if curses.has_colors():
            stdscr.addstr(y, 0, help_text, curses.color_pair(1))
        else:
            stdscr.addstr(y, 0, help_text, curses.A_REVERSE)
    except curses.error:
        pass


def _render_error_panel(
    stdscr: "curses.window", height: int, width: int, error_text: str
) -> None:
    """
    Render error panel overlay when crawler crashes.

    Args:
        stdscr: Curses window
        height: Terminal height
        width: Terminal width
        error_text: Error traceback text
    """
    # Calculate panel size (centered, 80% of screen)
    panel_height = max(10, int(height * 0.8))
    panel_width = max(40, int(width * 0.8))
    start_y = (height - panel_height) // 2
    start_x = (width - panel_width) // 2

    # Draw border
    try:
        for i in range(panel_height):
            y_pos = start_y + i
            if i == 0 or i == panel_height - 1:
                # Top and bottom border
                line = "+" + "-" * (panel_width - 2) + "+"
                stdscr.addstr(y_pos, start_x, line, curses.A_BOLD)
            else:
                # Side borders
                stdscr.addstr(y_pos, start_x, "|", curses.A_BOLD)
                stdscr.addstr(y_pos, start_x + panel_width - 1, "|", curses.A_BOLD)

        # Title
        title = " CRAWLER ERROR "
        title_x = start_x + (panel_width - len(title)) // 2
        if curses.has_colors():
            stdscr.addstr(start_y, title_x, title, curses.color_pair(3) | curses.A_BOLD)
        else:
            stdscr.addstr(start_y, title_x, title, curses.A_BOLD | curses.A_REVERSE)

        # Error text
        error_lines = error_text.split("\n")
        content_height = panel_height - 4  # Leave room for borders and footer
        content_width = panel_width - 4  # Leave room for borders and padding

        for i, line in enumerate(error_lines[:content_height]):
            if len(line) > content_width:
                line = line[:content_width - 3] + "..."
            y_pos = start_y + 2 + i
            x_pos = start_x + 2
            if curses.has_colors():
                stdscr.addstr(y_pos, x_pos, line, curses.color_pair(3))
            else:
                stdscr.addstr(y_pos, x_pos, line)

        # Footer
        footer = "Press 'q' to quit"
        footer_x = start_x + (panel_width - len(footer)) // 2
        stdscr.addstr(start_y + panel_height - 1, footer_x, footer, curses.A_BOLD)

    except curses.error:
        pass


def _prompt_save_delay(config: Config, original_delay: float) -> None:
    """
    Prompt user to save modified delay to config file.

    Args:
        config: Configuration object with current delay
        original_delay: Original delay value before modifications
    """
    try:
        print(
            f"\nDelay changed from {original_delay:.1f}s to {config.delay:.1f}s during session."
        )
        print("Save new delay to config? [y/N]: ", end="", flush=True)

        # Use select for timeout (Unix-like systems)
        ready, _, _ = select.select([sys.stdin], [], [], 5.0)

        if ready:
            response = sys.stdin.readline().strip().lower()
        else:
            response = "n"  # Default to no after timeout
            print("n (timeout)")

        if response in ("y", "yes"):
            # Update config file with new delay
            _update_config_delay(config.delay)
            print(f"Saved delay={config.delay:.1f}s to config file.")
        else:
            print("Delay not saved.")

    except Exception as e:
        # Non-interactive or error, just skip
        print(f"\nCould not prompt for config save: {e}")


def _update_config_delay(new_delay: float) -> None:
    """
    Update the delay value in the config file.

    Args:
        new_delay: New delay value to save
    """
    import os
    from pathlib import Path

    from .config import find_config_file

    # Try to find existing config file
    config_path = find_config_file()

    # If no config exists, create one in current directory
    if config_path is None:
        config_path = Path.cwd() / "docs2md.toml"

    try:
        if config_path.exists():
            # Read existing config
            content = config_path.read_text()

            # Check if [docs2md] section exists
            if "[docs2md]" in content:
                # Check if delay already exists
                import re

                delay_pattern = r"^delay\s*=\s*[\d.]+\s*$"
                if re.search(delay_pattern, content, re.MULTILINE):
                    # Replace existing delay
                    content = re.sub(
                        delay_pattern,
                        f"delay = {new_delay}",
                        content,
                        flags=re.MULTILINE,
                    )
                else:
                    # Add delay to [docs2md] section
                    content = content.replace(
                        "[docs2md]", f"[docs2md]\ndelay = {new_delay}"
                    )
            else:
                # Add entire [docs2md] section
                content += f"\n[docs2md]\ndelay = {new_delay}\n"

            config_path.write_text(content)
        else:
            # Create new config file
            config_path.write_text(f"[docs2md]\ndelay = {new_delay}\n")

    except Exception as e:
        print(f"Warning: Could not update config file: {e}")


# ============================================================================
# Layout Validation Tests (for development)
# ============================================================================
#
# Uncomment this section to test layout computation:
#
# if __name__ == "__main__":
#     # Test layout computation
#     print("Testing layout computation...\n")
#
#     # Test narrow/square layout (height * 1.2 >= width)
#     rects_narrow, help_y_narrow = compute_layout(40, 40)
#     print(f"Narrow/Square (40x40): help_y={help_y_narrow}")
#     print(f"  Layout type: {'WIDE' if is_wide_layout(40, 40) else 'NARROW'}")
#     for name, rect in rects_narrow.items():
#         print(f"  {name}: {rect} (h={rect_height(rect)}, w={rect_width(rect)})")
#
#     # Test wide layout
#     rects_wide, help_y_wide = compute_layout(30, 120)
#     print(f"\nWide (30x120): help_y={help_y_wide}")
#     print(f"  Layout type: {'WIDE' if is_wide_layout(30, 120) else 'NARROW'}")
#     for name, rect in rects_wide.items():
#         print(f"  {name}: {rect} (h={rect_height(rect)}, w={rect_width(rect)})")
#
#     # Test standard terminal (80x24 rotated = 24 rows x 80 cols)
#     rects_std, help_y_std = compute_layout(24, 80)
#     print(f"\nStandard 80x24 (24x80): help_y={help_y_std}")
#     print(f"  Layout type: {'WIDE' if is_wide_layout(24, 80) else 'NARROW'}")
#     for name, rect in rects_std.items():
#         print(f"  {name}: {rect} (h={rect_height(rect)}, w={rect_width(rect)})")
#
#     # Test edge case - tiny terminal (gets clamped to 10x20)
#     rects_tiny, help_y_tiny = compute_layout(8, 15)
#     print(f"\nTiny (8x15 -> clamped to 10x20): help_y={help_y_tiny}")
#     print(f"  Layout type: {'WIDE' if is_wide_layout(8, 15) else 'NARROW'}")
#     for name, rect in rects_tiny.items():
#         print(f"  {name}: {rect} (h={rect_height(rect)}, w={rect_width(rect)})")
#
#     # Test edge case - very wide terminal
#     rects_very_wide, help_y_very_wide = compute_layout(20, 200)
#     print(f"\nVery wide (20x200): help_y={help_y_very_wide}")
#     print(f"  Layout type: {'WIDE' if is_wide_layout(20, 200) else 'NARROW'}")
#     for name, rect in rects_very_wide.items():
#         print(f"  {name}: {rect} (h={rect_height(rect)}, w={rect_width(rect)})")
#
#     # Test edge case - very tall terminal (narrow)
#     rects_tall, help_y_tall = compute_layout(80, 60)
#     print(f"\nTall (80x60): help_y={help_y_tall}")
#     print(f"  Layout type: {'WIDE' if is_wide_layout(80, 60) else 'NARROW'}")
#     for name, rect in rects_tall.items():
#         print(f"  {name}: {rect} (h={rect_height(rect)}, w={rect_width(rect)})")
#
#     # Verify assertions for all layouts
#     print("\nVerifying layout correctness:")
#     test_cases = [
#         (40, 40, "narrow 40x40"),
#         (30, 120, "wide 30x120"),
#         (24, 80, "standard 24x80"),
#         (10, 20, "tiny 10x20"),
#         (80, 60, "tall 80x60"),
#     ]
#
#     for h, w, name in test_cases:
#         rects, help_y = compute_layout(h, w)
#         # Verify help_y
#         assert help_y == max(10, h) - 1, f"{name}: help_y mismatch"
#         # Verify all rects have positive dimensions
#         for rect_name, rect in rects.items():
#             assert rect_height(rect) >= 1, f"{name}/{rect_name}: non-positive height"
#             assert rect_width(rect) >= 1, f"{name}/{rect_name}: non-positive width"
#         print(f"  {name}: OK")
#
#     print("\nAll tests completed successfully!")
