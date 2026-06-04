"""
CLI Commands.

Defines the argparse commands and their execution logic for the alarm clock CLI.
"""

from __future__ import annotations

import argparse
import sys
import threading
import time
from datetime import datetime

from alarm_clock.core.alarm_manager import AlarmManager
from alarm_clock.core.scheduler import Scheduler, play_beep
from alarm_clock.models.alarm import Alarm
from alarm_clock.storage.json_storage import JsonStorage, StorageError
from alarm_clock.utils.display import (
    format_alarm_table,
    print_banner,
    print_error,
    print_info,
    print_success,
    print_warning,
)


def interactive_alarm_handler(manager: AlarmManager, alarm: Alarm) -> None:
    """Prompt the user interactively to snooze or dismiss a firing alarm.

    Plays sound continuously in a background thread until the user responds.
    """
    stop_beep = threading.Event()

    def beep_loop() -> None:
        while not stop_beep.is_set():
            play_beep()
            # Sleep in small steps to allow quick shutdown
            for _ in range(20):
                if stop_beep.is_set():
                    break
                time.sleep(0.1)

    beep_thread = threading.Thread(target=beep_loop, daemon=True)
    beep_thread.start()

    print("\n" + "=" * 50)
    print(f"🔔  ALARM TRIGGERED: {alarm.label} ({alarm.get_display_time()})")
    print("=" * 50)

    try:
        while True:
            sys.stdout.write("Snooze for 5 mins [s] or Dismiss [d]? ")
            sys.stdout.flush()
            choice = sys.stdin.readline().strip().lower()
            if choice == "s":
                manager.snooze_alarm(alarm.id, 5)
                print_success(f"Alarm '{alarm.label}' snoozed for 5 minutes.")
                break
            elif choice == "d":
                manager.dismiss_alarm(alarm.id)
                print_success(f"Alarm '{alarm.label}' dismissed.")
                break
            else:
                print_warning("Invalid option. Type 's' to snooze or 'd' to dismiss.")
    finally:
        stop_beep.set()
        beep_thread.join(timeout=1.0)
        print()  # Add space before resuming the clock display


def handle_add(manager: AlarmManager, args: argparse.Namespace) -> None:
    """Handle the 'add' subcommand."""
    try:
        alarm = manager.add_alarm(
            time=args.time, label=args.label, is_recurring=args.recurring
        )
        print_success(f"Added alarm: {alarm}")
    except ValueError as e:
        print_error(str(e))


def handle_remove(manager: AlarmManager, args: argparse.Namespace) -> None:
    """Handle the 'remove' subcommand."""
    try:
        alarm = manager.remove_alarm(args.id)
        print_success(f"Removed alarm: {alarm}")
    except ValueError as e:
        print_error(str(e))


def handle_list(manager: AlarmManager, args: argparse.Namespace) -> None:
    """Handle the 'list' subcommand."""
    # If --all is passed, show both active and inactive. Default is active-only (or all if not specified, let's look at requirements)
    # The plan says: "list [--all] — List alarms (active by default, --all includes inactive)"
    # Let's list active-only by default. If --all is passed, list everything.
    alarms = manager.list_alarms(active_only=not args.all)
    print(format_alarm_table(alarms))


def handle_snooze(manager: AlarmManager, args: argparse.Namespace) -> None:
    """Handle the 'snooze' subcommand."""
    try:
        alarm = manager.snooze_alarm(args.id, args.minutes)
        print_success(f"Snoozed alarm '{alarm.label}' until {alarm.snoozed_until}")
    except ValueError as e:
        print_error(str(e))


def handle_dismiss(manager: AlarmManager, args: argparse.Namespace) -> None:
    """Handle the 'dismiss' subcommand."""
    try:
        alarm = manager.dismiss_alarm(args.id)
        print_success(f"Dismissed alarm '{alarm.label}'.")
    except ValueError as e:
        print_error(str(e))


def handle_toggle(manager: AlarmManager, args: argparse.Namespace) -> None:
    """Handle the 'toggle' subcommand."""
    try:
        alarm = manager.toggle_alarm(args.id)
        status = "enabled" if alarm.is_active else "disabled"
        print_success(f"Alarm '{alarm.label}' is now {status} ({alarm.get_status()}).")
    except ValueError as e:
        print_error(str(e))


def handle_clear(manager: AlarmManager, args: argparse.Namespace) -> None:
    """Handle the 'clear' subcommand."""
    try:
        manager.storage.clear()
        print_success("All alarms cleared from storage.")
    except StorageError as e:
        print_error(str(e))


def handle_run(manager: AlarmManager, args: argparse.Namespace) -> None:
    """Handle the 'run' subcommand.

    Runs the scheduler service in the foreground with a live-updating clock.
    """
    print_banner()
    print_info("Initializing alarm monitoring service...")
    
    # Custom callback to handle interactive prompt when alarm fires
    def alarm_callback(alarm: Alarm) -> None:
        interactive_alarm_handler(manager, alarm)

    scheduler = Scheduler(manager, on_fire_callback=alarm_callback, poll_interval=1.0)

    print_info("Alarm clock service is active. Press Ctrl+C to exit.\n")

    try:
        while True:
            # Check alarms
            scheduler.tick()

            # Render live-updating clock line
            current_dt = datetime.now()
            time_str = current_dt.strftime("%Y-%m-%d %H:%M:%S")
            active_count = len(manager.list_alarms(active_only=True))
            
            # Print carriage return line
            sys.stdout.write(
                f"\r🕒 [{time_str}] Active alarms: {active_count} | Service running..."
            )
            sys.stdout.flush()

            time.sleep(1.0)
    except KeyboardInterrupt:
        print_info("\nGracefully shutting down alarm service. Goodbye!")


def create_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        description="Alarm Clock CLI Application with persistent storage and snooze functionality."
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # Add command
    parser_add = subparsers.add_parser("add", help="Add a new alarm")
    parser_add.add_argument(
        "time",
        help="Alarm time in 24-hour format HH:MM (e.g. 07:30 or 18:45)",
    )
    parser_add.add_argument(
        "--label",
        "-l",
        default="Alarm",
        help="Label describing the alarm (default: 'Alarm')",
    )
    parser_add.add_argument(
        "--recurring",
        "-r",
        action="store_true",
        help="Repeat the alarm daily",
    )

    # Remove command
    parser_remove = subparsers.add_parser("remove", help="Remove an alarm by ID or prefix")
    parser_remove.add_argument("id", help="The unique alarm ID or prefix")

    # List command
    parser_list = subparsers.add_parser("list", help="List configured alarms")
    parser_list.add_argument(
        "--all",
        "-a",
        action="store_true",
        help="List all alarms including inactive ones (default: active-only)",
    )

    # Snooze command
    parser_snooze = subparsers.add_parser("snooze", help="Snooze an active alarm")
    parser_snooze.add_argument("id", help="The alarm ID or prefix to snooze")
    parser_snooze.add_argument(
        "--minutes",
        "-m",
        type=int,
        default=5,
        help="Snooze duration in minutes (1-60, default: 5)",
    )

    # Dismiss command
    parser_dismiss = subparsers.add_parser("dismiss", help="Dismiss an alarm")
    parser_dismiss.add_argument("id", help="The alarm ID or prefix to dismiss")

    # Toggle command
    parser_toggle = subparsers.add_parser("toggle", help="Toggle alarm active/inactive status")
    parser_toggle.add_argument("id", help="The alarm ID or prefix to toggle")

    # Clear command
    subparsers.add_parser("clear", help="Clear all stored alarms")

    # Run command
    subparsers.add_parser("run", help="Start the alarm scheduler in the foreground")

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI Entry Point."""
    parser = create_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    # Instantiate manager (defaults to alarms.json in cwd)
    manager = AlarmManager()

    # Route subcommands
    handlers = {
        "add": handle_add,
        "remove": handle_remove,
        "list": handle_list,
        "snooze": handle_snooze,
        "dismiss": handle_dismiss,
        "toggle": handle_toggle,
        "clear": handle_clear,
        "run": handle_run,
    }

    try:
        handlers[args.command](manager, args)
    except Exception as e:
        print_error(f"An unexpected error occurred: {e}")
        return 1

    return 0
