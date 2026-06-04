# Alarm Clock CLI Application

A production-quality Python Command-Line Interface (CLI) alarm clock application featuring persistent storage, a background scheduler service, native audio beep alerts (on Windows), snooze/dismiss mechanisms, and a live terminal clock face.

---

## Key Features
* 📁 **Persistent Storage**: Alarms are saved in a local, thread-safe, and atomic `alarms.json` file.
* 🕒 **Time Format Conversion**: Uses unambiguous 24-hour time (`HH:MM`) internally, but displays user-friendly 12-hour AM/PM times in the CLI.
* 🔁 **Recurring Alarms**: Supports daily repeating alarms as well as one-time alarms.
* 🔔 **Interactive Alerting**: A background time-monitoring loop plays double-beeps (using standard `winsound` on Windows) and prompts you to Snooze or Dismiss directly on screen.
* ⚡ **Git-style Short IDs**: Perform operations using the first few characters of the generated alarm ID instead of typing the entire string.
* 📊 **ASCII Tables & Colors**: Styled tables for listing alarms with colorized terminal logging.

---

## Directory Structure

```text
Senior_Software_engineering/
│
├── alarm_clock/
│   ├── __init__.py           # Package information
│   ├── __main__.py           # Entrypoint for python -m execution
│   │
│   ├── cli/
│   │   ├── __init__.py
│   │   └── commands.py       # Argparse CLI configuration & interactive loop
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── alarm_manager.py  # Orchestrates business logic, CRUD & prefix matching
│   │   └── scheduler.py      # Background checking loop & audio beeps
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   └── alarm.py          # Alarm data structure, validation & format conversion
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   └── json_storage.py   # Thread-safe, atomic read/write file backend
│   │
│   └── utils/
│       ├── __init__.py
│       └── display.py        # Pretty ASCII table formatting & ANSI colors
│
├── tests/                    # Comprehensive unit and integration test suite
│   ├── __init__.py
│   ├── test_alarm.py
│   ├── test_alarm_manager.py
│   └── test_storage.py
│
├── alarms.json               # Storage file generated automatically
└── README.md
```

---

## Installation & Setup

### Requirements
* Python 3.10 or higher
* No runtime dependencies required (uses Python Standard Library only).

### Development Dependencies (Optional, for testing)
To install test-running utilities:
```bash
python -m pip install pytest
```

---

## CLI Usage Guide

To run any command, open your terminal in the project's root folder and call `python -m alarm_clock` followed by the subcommand.

### 1. Start the Active Alarm Monitor Service
```bash
python -m alarm_clock run
```
* Runs the foreground scheduler checking for alarms every second.
* Renders a live clock indicating current time and active alarm count: `🕒 [2026-06-04 17:00:00] Active alarms: 2 | Service running...`.
* When an alarm is triggered: plays beeping sounds and prompts: `Snooze for 5 mins [s] or Dismiss [d]?`.

### 2. Add a New Alarm
```bash
# Add a daily recurring alarm
python -m alarm_clock add 07:30 --label "Wake Up" --recurring

# Add a one-time alarm
python -m alarm_clock add 18:00 --label "Gym"
```

### 3. List All Alarms
```bash
# List active alarms only
python -m alarm_clock list

# List all alarms (including inactive ones)
python -m alarm_clock list --all
```

### 4. Delete/Remove an Alarm
Alarms can be removed by their full ID or a unique ID prefix (e.g. `6aa1` instead of `6aa131b5`):
```bash
python -m alarm_clock remove <id_or_prefix>
```

### 5. Toggle Alarm Status (Enable/Disable)
Instantly disable or re-enable an alarm without deleting it:
```bash
python -m alarm_clock toggle <id_or_prefix>
```

### 6. Snooze or Dismiss Alarms (Manual)
To manually snooze or dismiss an alarm without utilizing the live monitor prompt:
```bash
# Snooze for 10 minutes
python -m alarm_clock snooze <id_or_prefix> --minutes 10

# Dismiss the alarm
python -m alarm_clock dismiss <id_or_prefix>
```

### 7. Clear All Alarms
Removes all stored alarms and resets the local database:
```bash
python -m alarm_clock clear
```

---

## Running Tests

Run the full automated test suite to ensure the system is operating correctly:
```bash
python -m pytest tests/ -v
```
