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
from typing import Optional

from .config import Config
from .crawler import CrawlStats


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
    original_delay = config.delay

    try:
        curses.wrapper(lambda stdscr: _tui_loop(stdscr, config, stats, crawler_thread))
    finally:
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

    # Enable mouse support for scroll wheel
    try:
        curses.mousemask(curses.ALL_MOUSE_EVENTS | curses.REPORT_MOUSE_POSITION)
        # Disable terminal's alt screen scroll mode to capture wheel events
        stdscr.keypad(True)
    except:
        pass  # Mouse support optional

    # Initialize color pairs if colors are available
    if curses.has_colors():
        curses.start_color()
        curses.init_pair(1, curses.COLOR_GREEN, curses.COLOR_BLACK)
        curses.init_pair(2, curses.COLOR_YELLOW, curses.COLOR_BLACK)
        curses.init_pair(3, curses.COLOR_RED, curses.COLOR_BLACK)
        curses.init_pair(4, curses.COLOR_CYAN, curses.COLOR_BLACK)

    scroll_offset = 0
    spinner_frame = 0
    spinner_frames = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
    auto_scroll = True  # Track if we should auto-scroll logs
    last_log_len = 0  # Track log count to detect new arrivals
    last_logs_removed = 0  # Track removed logs for viewport compensation

    while True:
        # 1. Check if crawler finished or stop requested
        if not crawler_thread.is_alive() and stats.crawler_error is None:
            # Normal completion - wait a moment for user to see final state
            time.sleep(1)
            break

        if stats.stop_requested and not crawler_thread.is_alive():
            # User quit and crawler stopped
            break

        # 2. Get terminal size
        try:
            height, width = stdscr.getmaxyx()
        except curses.error:
            # Terminal resize in progress, skip this iteration
            time.sleep(0.1)
            continue

        # 3. Determine panel visibility based on height (adaptive layout)
        show_status = True
        show_help = True
        show_url = True
        show_logs = True
        small_terminal_warning = False

        if height < 4:
            # Status bar only + warning
            show_help = False
            show_url = False
            show_logs = False
            small_terminal_warning = True
        elif height < 7:
            # Status + help + warning
            show_url = False
            show_logs = False
            small_terminal_warning = True
        elif height < 10:
            # Status + help + URL
            show_logs = False

        # Calculate visible log window height for proportional scrolling
        if show_logs:
            log_start_line = 2 if show_url else 1
            log_end_line = height - (1 if show_help else 0)
            visible_log_height = max(0, log_end_line - log_start_line)
        else:
            visible_log_height = 0

        # Stabilize viewport when logs change while manually scrolled
        total_logs = len(stats.log_lines)
        if not auto_scroll:
            # Calculate actual logs added (accounting for buffer rolling)
            # When buffer is full, logs are removed from front and added to back
            # We need to track BOTH to keep viewport stable
            actual_total_logs = total_logs + stats.logs_removed
            last_actual_total = last_log_len + last_logs_removed
            logs_added = actual_total_logs - last_actual_total

            if logs_added != 0:
                # Adjust scroll_offset to compensate for new logs
                scroll_offset += logs_added
                # Clamp to valid range
                max_scroll = max(0, total_logs - visible_log_height)
                scroll_offset = max(0, min(scroll_offset, max_scroll))

        last_log_len = total_logs
        last_logs_removed = stats.logs_removed

        # 4. Clear screen
        stdscr.clear()

        # 5. Render visible panels
        try:
            if show_status:
                _render_status_bar(
                    stdscr,
                    0,
                    width,
                    stats,
                    config,
                    spinner_frames[spinner_frame],
                    small_terminal_warning,
                )

            if show_url:
                _render_current_url(stdscr, 1, width, stats)

            if show_logs:
                log_start_line = 2 if show_url else 1
                log_end_line = height - (1 if show_help else 0)
                _render_log_window(
                    stdscr, log_start_line, log_end_line, width, stats, scroll_offset
                )

            if show_help:
                _render_help_line(stdscr, height - 1, width)

            if stats.crawler_error is not None:
                _render_error_panel(stdscr, height, width, stats.crawler_error)

        except curses.error:
            # Screen too small or other rendering issue, skip
            pass

        # 6. Refresh screen
        try:
            stdscr.refresh()
        except curses.error:
            pass

        # 7. Handle keyboard input
        try:
            key = stdscr.getch()
            if key == ord("q") or key == ord("Q"):
                stats.stop_requested = True
            elif key == ord("p") or key == ord("P"):
                stats.paused = not stats.paused
            elif key == ord("+") or key == ord("="):
                config.delay = max(0.0, config.delay - 0.1)
            elif key == ord("-") or key == ord("_"):
                config.delay = min(10.0, config.delay + 0.1)
            elif key == curses.KEY_UP and show_logs:
                # Compute scroll step based on configuration
                if config.scroll_lines > 0:
                    step = config.scroll_lines
                else:
                    step = max(1, visible_log_height // 2)
                # Scroll up by step
                max_scroll = max(0, len(stats.log_lines) - visible_log_height)
                scroll_offset = min(scroll_offset + step, max_scroll)
                auto_scroll = False  # Manual scroll disables auto-scroll
            elif key == curses.KEY_DOWN and show_logs:
                # Compute scroll step based on configuration
                if config.scroll_lines > 0:
                    step = config.scroll_lines
                else:
                    step = max(1, visible_log_height // 2)
                # Scroll down by step
                scroll_offset = max(scroll_offset - step, 0)
                if scroll_offset == 0:
                    auto_scroll = True  # Re-enable auto-scroll when at bottom
            elif key == curses.KEY_PPAGE and show_logs:
                # Page Up (often sent by mouse scroll wheel up)
                if config.scroll_lines > 0:
                    step = config.scroll_lines
                else:
                    step = max(1, visible_log_height // 2)
                max_scroll = max(0, len(stats.log_lines) - visible_log_height)
                scroll_offset = min(scroll_offset + step, max_scroll)
                auto_scroll = False  # Manual scroll disables auto-scroll
            elif key == curses.KEY_NPAGE and show_logs:
                # Page Down (often sent by mouse scroll wheel down)
                if config.scroll_lines > 0:
                    step = config.scroll_lines
                else:
                    step = max(1, visible_log_height // 2)
                scroll_offset = max(scroll_offset - step, 0)
                if scroll_offset == 0:
                    auto_scroll = True  # Re-enable auto-scroll when at bottom
            elif key == curses.KEY_HOME and show_logs:
                # Jump to top of logs
                max_scroll = max(0, len(stats.log_lines) - visible_log_height)
                scroll_offset = max_scroll
                auto_scroll = False
            elif key == curses.KEY_END and show_logs:
                # Jump to bottom of logs
                scroll_offset = 0
                auto_scroll = True
            elif key == curses.KEY_MOUSE and show_logs:
                # Handle mouse scroll wheel
                try:
                    _, _, _, _, bstate = curses.getmouse()
                    # Compute scroll step
                    if config.scroll_lines > 0:
                        step = config.scroll_lines
                    else:
                        step = max(1, visible_log_height // 2)

                    # Check for scroll up (button 4) or scroll down (button 5)
                    # BUTTON4_PRESSED = scroll up, BUTTON5_PRESSED = scroll down
                    if bstate & curses.BUTTON4_PRESSED:
                        # Scroll up
                        max_scroll = max(0, len(stats.log_lines) - visible_log_height)
                        scroll_offset = min(scroll_offset + step, max_scroll)
                        auto_scroll = False
                    elif bstate & curses.BUTTON5_PRESSED:
                        # Scroll down
                        scroll_offset = max(scroll_offset - step, 0)
                        if scroll_offset == 0:
                            auto_scroll = True
                except:
                    pass  # Ignore mouse errors
        except:
            pass

        # 8. Enforce auto-scroll semantics
        if auto_scroll or not show_logs:
            scroll_offset = 0

        # 9. Update spinner
        spinner_frame = (spinner_frame + 1) % len(spinner_frames)

        # 10. Sleep briefly to avoid CPU spinning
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
    # Calculate elapsed time
    elapsed = time.time() - stats.start_time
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
    total_logs = len(stats.log_lines)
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

    logs_to_show = stats.log_lines[start_idx:end_idx]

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
