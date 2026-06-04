"""
AlarmManager handles the business logic of alarm operations.

It orchestrates the Alarm model and JsonStorage components to implement
CRUD operations, alarm status changes (snooze, dismiss, toggle), and ID lookup.
"""

from __future__ import annotations

from typing import Optional
from alarm_clock.models.alarm import Alarm
from alarm_clock.storage.json_storage import JsonStorage


class AlarmManager:
    """Orchestrates alarm management workflows and persists state.

    Provides a clean business logic layer above models and storage.
    Handles partial ID lookup/matching for user convenience.
    """

    def __init__(self, storage: Optional[JsonStorage] = None) -> None:
        """Initialize the AlarmManager.

        Args:
            storage: Optional JsonStorage instance. If None, a default JsonStorage is created.
        """
        self.storage = storage or JsonStorage()

    def _get_all_alarms(self) -> list[Alarm]:
        """Load and deserialize all alarms from storage."""
        data_list = self.storage.load_alarms()
        return [Alarm.from_dict(d) for d in data_list]

    def _save_all_alarms(self, alarms: list[Alarm]) -> None:
        """Save a list of Alarm objects to storage."""
        self.storage.save_alarms(alarms)

    def _find_alarm_by_id_or_prefix(self, alarm_id: str, alarms: list[Alarm]) -> Alarm:
        """Find an alarm by full ID or a unique prefix.

        Args:
            alarm_id: Full or partial ID string.
            alarms: List of alarms to search in.

        Returns:
            The matching Alarm object.

        Raises:
            ValueError: If no alarm matches or if the prefix is ambiguous (multiple matches).
        """
        if not alarm_id:
            raise ValueError("Alarm ID/prefix cannot be empty.")

        matches = [alarm for alarm in alarms if alarm.id.startswith(alarm_id)]

        if not matches:
            raise ValueError(f"No alarm found with ID/prefix '{alarm_id}'.")
        if len(matches) > 1:
            matching_ids = ", ".join(alarm.id for alarm in matches)
            raise ValueError(
                f"Ambiguous alarm ID prefix '{alarm_id}'. "
                f"Matches multiple alarms: {matching_ids}."
            )

        return matches[0]

    # ── Public API ──────────────────────────────────────────────────────

    def add_alarm(
        self, time: str, label: str = "Alarm", is_recurring: bool = False
    ) -> Alarm:
        """Create, validate, persist, and return a new alarm.

        Args:
            time: Alarm time in HH:MM format (24-hour).
            label: Text description for the alarm.
            is_recurring: Whether the alarm repeats daily.

        Returns:
            The newly created Alarm instance.
        """
        # Alarm initialization will automatically run validation (__post_init__)
        new_alarm = Alarm(time=time, label=label, is_recurring=is_recurring)
        
        alarms = self._get_all_alarms()
        alarms.append(new_alarm)
        self._save_all_alarms(alarms)
        
        return new_alarm

    def get_alarm(self, alarm_id: str) -> Optional[Alarm]:
        """Retrieve an alarm by ID or prefix.

        Args:
            alarm_id: The ID or prefix to search for.

        Returns:
            The Alarm instance if found, or None.
        """
        alarms = self._get_all_alarms()
        try:
            return self._find_alarm_by_id_or_prefix(alarm_id, alarms)
        except ValueError:
            return None

    def remove_alarm(self, alarm_id: str) -> Alarm:
        """Remove an alarm by ID or prefix.

        Args:
            alarm_id: The ID or prefix of the alarm to remove.

        Returns:
            The removed Alarm instance.

        Raises:
            ValueError: If the alarm is not found or prefix is ambiguous.
        """
        alarms = self._get_all_alarms()
        target = self._find_alarm_by_id_or_prefix(alarm_id, alarms)
        alarms.remove(target)
        self._save_all_alarms(alarms)
        return target

    def list_alarms(self, active_only: bool = False) -> list[Alarm]:
        """List all current alarms, sorted by time.

        Args:
            active_only: If True, filters out inactive alarms.

        Returns:
            Sorted list of Alarm instances.
        """
        alarms = self._get_all_alarms()
        if active_only:
            alarms = [a for a in alarms if a.is_active]
        
        # Sort primarily by time (HH:MM)
        alarms.sort(key=lambda a: a.time)
        return alarms

    def snooze_alarm(self, alarm_id: str, minutes: int) -> Alarm:
        """Snooze a specified alarm.

        Args:
            alarm_id: The ID or prefix of the alarm to snooze.
            minutes: Snooze duration in minutes.

        Returns:
            The updated Alarm instance.

        Raises:
            ValueError: If the alarm is not found, prefix is ambiguous, or minutes is invalid.
        """
        alarms = self._get_all_alarms()
        target = self._find_alarm_by_id_or_prefix(alarm_id, alarms)
        
        if not target.is_active:
            raise ValueError(f"Cannot snooze inactive alarm '{target.id}'.")
            
        target.snooze(minutes)
        self._save_all_alarms(alarms)
        return target

    def dismiss_alarm(self, alarm_id: str) -> Alarm:
        """Dismiss a firing/snoozed alarm.

        Args:
            alarm_id: The ID or prefix of the alarm to dismiss.

        Returns:
            The updated Alarm instance.

        Raises:
            ValueError: If the alarm is not found or prefix is ambiguous.
        """
        alarms = self._get_all_alarms()
        target = self._find_alarm_by_id_or_prefix(alarm_id, alarms)
        target.dismiss()
        self._save_all_alarms(alarms)
        return target

    def toggle_alarm(self, alarm_id: str) -> Alarm:
        """Toggle the active state of an alarm.

        If disabling, any active snooze is cleared.

        Args:
            alarm_id: The ID or prefix of the alarm to toggle.

        Returns:
            The updated Alarm instance.

        Raises:
            ValueError: If the alarm is not found or prefix is ambiguous.
        """
        alarms = self._get_all_alarms()
        target = self._find_alarm_by_id_or_prefix(alarm_id, alarms)
        
        target.is_active = not target.is_active
        if not target.is_active:
            target.snoozed_until = None  # Clear snooze if disabled
            
        self._save_all_alarms(alarms)
        return target
