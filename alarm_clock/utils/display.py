"""
Display and formatting utilities for the Alarm Clock CLI.

Provides ANSI color formatting and pretty CLI table rendering for alarms.
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from alarm_clock.models.alarm import Alarm

# ANSI Escape Sequences for Colors
RESET = "\033[0m"
BOLD = "\033[1m"
GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
MAGENTA = "\033[35m"

def supports_color() -> bool:
    """Check if the current terminal supports color output."""
    plat = sys.platform
    supported_platform = plat != "win32" or "ANSICON" in sys.environ
    is_a_tty = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
    return supported_platform and is_a_tty

# Note: Even if not fully supported on standard Windows Command Prompt without adjustments,
# Python's default colorama or just printing works in most modern terminals (VS Code, Windows Terminal).
# We'll use simple wrappers.

def colorize(text: str, color_code: str) -> str:
    """Wrap text in ANSI color codes if terminal supports it."""
    # We can always return colorized string, modern terminals support it
    return f"{color_code}{text}{RESET}"

def print_success(msg: str) -> None:
    """Print a success message in green."""
    print(colorize(f"✔ {msg}", GREEN))

def print_error(msg: str) -> None:
    """Print an error message in red."""
    print(colorize(f"✘ Error: {msg}", RED), file=sys.stderr)

def print_warning(msg: str) -> None:
    """Print a warning message in yellow."""
    print(colorize(f"⚠ Warning: {msg}", YELLOW))

def print_info(msg: str) -> None:
    """Print an informational message in cyan."""
    print(colorize(msg, CYAN))

def print_banner() -> None:
    """Print the startup banner for the Alarm Clock application."""
    banner = f"""
{BOLD}{MAGENTA}┌────────────────────────────────────────┐
│        ALARM CLOCK CLI SERVICE         │
└────────────────────────────────────────┘{RESET}
"""
    print(banner)

def format_alarm_table(alarms: list[Alarm]) -> str:
    """Render a list of alarms as a pretty ASCII table.

    Args:
        alarms: A list of Alarm objects.

    Returns:
        A string representing the formatted table.
    """
    if not alarms:
        return "No alarms configured."

    # Column configurations: (Header, Width, Align)
    headers = [
        ("ID", 8, "<"),
        ("Time (AM/PM)", 13, "<"),
        ("Label", 25, "<"),
        ("Repeat", 6, "^"),
        ("Status", 20, "<")
    ]

    # Create format string based on column settings
    format_parts = []
    for _, width, align in headers:
        format_parts.append(f"{{:{align}{width}}}")
    row_fmt = " │ ".join(format_parts)
    row_fmt = f"│ {row_fmt} │"

    # Divider lines
    div_parts = []
    for _, width, _ in headers:
        div_parts.append("─" * width)
    
    top_border    = "┌─" + "─┬─".join(div_parts) + "─┐"
    middle_border = "├─" + "─┼─".join(div_parts) + "─┤"
    bottom_border = "└─" + "─┴─".join(div_parts) + "─┘"

    # Header Row
    header_names = [h[0] for h in headers]
    header_row = row_fmt.format(*header_names)

    lines = [
        top_border,
        header_row,
        middle_border
    ]

    for alarm in alarms:
        recur_str = "Yes" if alarm.is_recurring else "No"
        # Style status based on value
        status = alarm.get_status()
        
        # Format the row contents
        lines.append(row_fmt.format(
            alarm.id,
            alarm.get_display_time(),
            alarm.label[:25],
            recur_str,
            status
        ))

    lines.append(bottom_border)
    return "\n".join(lines)
