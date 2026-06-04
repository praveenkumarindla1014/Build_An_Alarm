"""Unit tests for the AlarmManager business logic layer."""

import pytest
from datetime import datetime
from alarm_clock.core.alarm_manager import AlarmManager
from alarm_clock.storage.json_storage import JsonStorage


@pytest.fixture
def manager(tmp_path):
    filepath = tmp_path / "alarms.json"
    storage = JsonStorage(filepath=filepath)
    return AlarmManager(storage=storage)


def test_add_and_list_alarms(manager):
    assert len(manager.list_alarms()) == 0

    alarm1 = manager.add_alarm(time="08:30", label="Morning", is_recurring=True)
    alarm2 = manager.add_alarm(time="06:15", label="Workout")

    # Listing should sort by time
    alarms = manager.list_alarms()
    assert len(alarms) == 2
    assert alarms[0].id == alarm2.id  # 06:15 before 08:30
    assert alarms[1].id == alarm1.id


def test_list_active_only(manager):
    manager.add_alarm(time="08:00", label="Active")
    inactive_alarm = manager.add_alarm(time="09:00", label="Inactive")
    manager.toggle_alarm(inactive_alarm.id)  # Toggle to inactive

    active_only = manager.list_alarms(active_only=True)
    all_alarms = manager.list_alarms(active_only=False)

    assert len(active_only) == 1
    assert active_only[0].label == "Active"
    assert len(all_alarms) == 2


def test_get_and_find_by_prefix(manager):
    alarm = manager.add_alarm(time="10:00", label="Coffee")
    alarm_id = alarm.id
    prefix = alarm_id[:4]

    # Find by exact ID
    found_exact = manager.get_alarm(alarm_id)
    assert found_exact is not None
    assert found_exact.id == alarm_id

    # Find by unique prefix
    found_prefix = manager.get_alarm(prefix)
    assert found_prefix is not None
    assert found_prefix.id == alarm_id

    # Find non-existent ID
    assert manager.get_alarm("invalid_id") is None


def test_ambiguous_prefix_matching(manager):
    # Manually create alarms to force sharing the same prefix for testing
    # Note: Alarm IDs are randomized but we can force it by overriding in list before saving
    alarms = manager._get_all_alarms()
    alarm1 = manager.add_alarm(time="08:00")
    alarm2 = manager.add_alarm(time="09:00")
    
    # Force IDs to start with same prefix
    alarm1.id = "abcdef12"
    alarm2.id = "abcd9999"
    manager._save_all_alarms([alarm1, alarm2])

    # Prefix 'abc' matches both, which is ambiguous
    with pytest.raises(ValueError, match="Ambiguous alarm ID prefix"):
        manager.remove_alarm("abc")


def test_remove_alarm(manager):
    alarm1 = manager.add_alarm(time="08:00")
    alarm2 = manager.add_alarm(time="09:00")

    removed = manager.remove_alarm(alarm1.id[:4])  # Using prefix
    assert removed.id == alarm1.id

    remaining = manager.list_alarms()
    assert len(remaining) == 1
    assert remaining[0].id == alarm2.id


def test_snooze_dismiss_workflows(manager):
    alarm = manager.add_alarm(time="07:00", label="Test Alarm")

    # Snooze alarm
    snoozed = manager.snooze_alarm(alarm.id, minutes=5)
    assert snoozed.snoozed_until is not None

    # Load from storage and verify snooze persists
    fresh_alarm = manager.get_alarm(alarm.id)
    assert fresh_alarm.snoozed_until is not None

    # Snooze inactive alarm should fail
    manager.toggle_alarm(alarm.id)  # Deactivate
    with pytest.raises(ValueError, match="Cannot snooze inactive alarm"):
        manager.snooze_alarm(alarm.id, 5)

    # Reactivate and dismiss
    manager.toggle_alarm(alarm.id)
    manager.snooze_alarm(alarm.id, 5)
    dismissed = manager.dismiss_alarm(alarm.id)
    assert dismissed.snoozed_until is None
    assert dismissed.is_active is False  # Non-recurring goes inactive on dismiss
