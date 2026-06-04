"""
Alarm data model.

Defines the Alarm dataclass with validation, serialization, and
helper methods for the alarm clock application.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional


# Constants for validation
TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")
MAX_LABEL_LENGTH = 50
DEFAULT_SNOOZE_MINUTES = 5


@dataclass
class Alarm:
    """Represents a single alarm with time, label, and scheduling metadata.

    Attributes:
        id: Unique 8-character hex identifier.
        time: Alarm time in HH:MM 24-hour format.
        label: User-defined label for the alarm.
        is_recurring: Whether the alarm repeats daily.
        is_active: Whether the alarm is currently enabled.
        snoozed_until: ISO datetime string if alarm is snoozed; None otherwise.
        created_at: ISO datetime string of when the alarm was created.
    """

    time: str
    label: str = "Alarm"
    is_recurring: bool = False
    is_active: bool = True
    snoozed_until: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])

    def __post_init__(self) -> None:
        """Validate alarm fields after initialization."""
        self._validate_time(self.time)
        self._validate_label(self.label)

    # ── Validation ──────────────────────────────────────────────────────

    @staticmethod
    def _validate_time(time_str: str) -> None:
        """Validate that time string matches HH:MM 24-hour format.

        Args:
            time_str: Time string to validate.

        Raises:
            ValueError: If the time format is invalid.
        """
        if not TIME_PATTERN.match(time_str):
            raise ValueError(
                f"Invalid time format '{time_str}'. "
                f"Expected HH:MM in 24-hour format (e.g., 07:30, 14:00)."
            )

    @staticmethod
    def _validate_label(label: str) -> None:
        """Validate the alarm label.

        Args:
            label: Label string to validate.

        Raises:
            ValueError: If the label is empty or exceeds max length.
        """
        if not label or not label.strip():
            raise ValueError("Alarm label cannot be empty.")
        if len(label) > MAX_LABEL_LENGTH:
            raise ValueError(
                f"Alarm label too long ({len(label)} chars). "
                f"Maximum is {MAX_LABEL_LENGTH} characters."
            )

    # ── Serialization ───────────────────────────────────────────────────

    def to_dict(self) -> dict:
        """Serialize the alarm to a JSON-compatible dictionary.

        Returns:
            Dictionary representation of the alarm.
        """
        return {
            "id": self.id,
            "time": self.time,
            "label": self.label,
            "is_recurring": self.is_recurring,
            "is_active": self.is_active,
            "snoozed_until": self.snoozed_until,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Alarm:
        """Deserialize an alarm from a dictionary.

        Args:
            data: Dictionary containing alarm fields.

        Returns:
            An Alarm instance.

        Raises:
            KeyError: If required fields are missing.
            ValueError: If field values are invalid.
        """
        try:
            return cls(
                id=data["id"],
                time=data["time"],
                label=data.get("label", "Alarm"),
                is_recurring=data.get("is_recurring", False),
                is_active=data.get("is_active", True),
                snoozed_until=data.get("snoozed_until"),
                created_at=data.get("created_at", datetime.now().isoformat(timespec="seconds")),
            )
        except KeyError as e:
            raise KeyError(f"Missing required alarm field: {e}") from e

    # ── Alarm Logic ─────────────────────────────────────────────────────

    def should_fire(self, current_time: datetime) -> bool:
        """Check if this alarm should fire at the given time.

        Considers snooze state: if snoozed, checks against snoozed_until
        instead of the base alarm time.

        Args:
            current_time: The current datetime to check against.

        Returns:
            True if the alarm should fire now.
        """
        if not self.is_active:
            return False

        current_hm = current_time.strftime("%H:%M")

        # If snoozed, check against the snooze time
        if self.snoozed_until:
            try:
                snooze_dt = datetime.fromisoformat(self.snoozed_until)
                snooze_hm = snooze_dt.strftime("%H:%M")
                # Check if snooze time matches AND we're on or past the snooze date
                if current_hm == snooze_hm and current_time >= snooze_dt.replace(second=0, microsecond=0):
                    return True
            except ValueError:
                # If snoozed_until is corrupt, fall through to normal check
                pass
            return False

        # Normal time check
        return current_hm == self.time

    def snooze(self, minutes: int = DEFAULT_SNOOZE_MINUTES) -> None:
        """Snooze the alarm for the specified number of minutes.

        Args:
            minutes: Number of minutes to snooze. Must be between 1 and 60.

        Raises:
            ValueError: If minutes is out of valid range.
        """
        if not 1 <= minutes <= 60:
            raise ValueError(f"Snooze duration must be between 1 and 60 minutes, got {minutes}.")

        snooze_time = datetime.now() + timedelta(minutes=minutes)
        self.snoozed_until = snooze_time.isoformat(timespec="seconds")

    def dismiss(self) -> None:
        """Dismiss the alarm after it fires.

        For recurring alarms: clears snooze state so it fires again tomorrow.
        For one-time alarms: deactivates the alarm entirely.
        """
        self.snoozed_until = None
        if not self.is_recurring:
            self.is_active = False

    def get_display_time(self) -> str:
        """Get a human-friendly display string for the alarm time.

        Returns:
            Formatted time string with AM/PM indicator.
        """
        hour, minute = map(int, self.time.split(":"))
        period = "AM" if hour < 12 else "PM"
        display_hour = hour % 12 or 12
        return f"{display_hour:02d}:{minute:02d} {period}"

    def get_status(self) -> str:
        """Get a human-readable status string.

        Returns:
            Status string: 'Active', 'Snoozed', or 'Inactive'.
        """
        if not self.is_active:
            return "Inactive"
        if self.snoozed_until:
            try:
                snooze_dt = datetime.fromisoformat(self.snoozed_until)
                return f"Snoozed until {snooze_dt.strftime('%H:%M')}"
            except ValueError:
                return "Snoozed"
        return "Active"

    def __str__(self) -> str:
        """Human-readable string representation."""
        recur = " 🔁" if self.is_recurring else ""
        return f"[{self.id}] {self.get_display_time()} - {self.label}{recur} ({self.get_status()})"
