"""Unit tests for the Alarm model."""

# pyrefly: ignore [missing-import]
import pytest
from datetime import datetime, timedelta
from alarm_clock.models.alarm import Alarm


def test_alarm_initialization_and_validation():
    # Valid alarm
    alarm = Alarm(time="07:30", label="Wake Up", is_recurring=True)
    assert alarm.time == "07:30"
    assert alarm.label == "Wake Up"
    assert alarm.is_recurring is True
    assert alarm.is_active is True
    assert alarm.snoozed_until is None
    assert len(alarm.id) == 8

    # Invalid time format
    with pytest.raises(ValueError, match="Invalid time format"):
        Alarm(time="7:30")  # Missing leading zero
    with pytest.raises(ValueError, match="Invalid time format"):
        Alarm(time="24:00")  # Hour out of bounds
    with pytest.raises(ValueError, match="Invalid time format"):
        Alarm(time="12:60")  # Minute out of bounds

    # Invalid labels
    with pytest.raises(ValueError, match="label cannot be empty"):
        Alarm(time="08:00", label="")
    with pytest.raises(ValueError, match="label cannot be empty"):
        Alarm(time="08:00", label="   ")
    with pytest.raises(ValueError, match="Alarm label too long"):
        Alarm(time="08:00", label="a" * 51)


def test_alarm_serialization():
    original = Alarm(
        time="22:15",
        label="Night sleep",
        is_recurring=False,
        is_active=True,
        snoozed_until="2026-06-04T22:20:00",
    )
    data = original.to_dict()
    
    assert data["time"] == "22:15"
    assert data["label"] == "Night sleep"
    assert data["is_recurring"] is False
    assert data["is_active"] is True
    assert data["snoozed_until"] == "2026-06-04T22:20:00"
    assert data["id"] == original.id

    deserialized = Alarm.from_dict(data)
    assert deserialized.id == original.id
    assert deserialized.time == original.time
    assert deserialized.label == original.label
    assert deserialized.is_recurring == original.is_recurring
    assert deserialized.is_active == original.is_active
    assert deserialized.snoozed_until == original.snoozed_until


def test_should_fire_normal():
    alarm = Alarm(time="08:30", is_active=True)
    
    # Matching time
    dt_match = datetime(2026, 6, 4, 8, 30, 15)
    assert alarm.should_fire(dt_match) is True

    # Non-matching time
    dt_non_match = datetime(2026, 6, 4, 8, 31, 00)
    assert alarm.should_fire(dt_non_match) is False

    # Inactive alarm should not fire
    alarm.is_active = False
    assert alarm.should_fire(dt_match) is False


def test_should_fire_snoozed():
    alarm = Alarm(time="08:30", is_active=True)
    
    # Set snooze until 08:35
    snooze_dt = datetime(2026, 6, 4, 8, 35, 0)
    alarm.snoozed_until = snooze_dt.isoformat()

    # Original time should not fire
    dt_orig = datetime(2026, 6, 4, 8, 30, 0)
    assert alarm.should_fire(dt_orig) is False

    # Snooze time should fire
    dt_snooze = datetime(2026, 6, 4, 8, 35, 5)
    assert alarm.should_fire(dt_snooze) is True

    # Snooze time but before date/time (e.g. earlier hour/day)
    dt_before = datetime(2026, 6, 3, 8, 35, 0)
    assert alarm.should_fire(dt_before) is False


def test_snooze_and_dismiss():
    # Test snooze
    alarm = Alarm(time="09:00", is_recurring=False)
    alarm.snooze(minutes=10)
    assert alarm.snoozed_until is not None
    snooze_dt = datetime.fromisoformat(alarm.snoozed_until)
    # Check that it's roughly 10 minutes from now
    diff = snooze_dt - datetime.now()
    assert abs(diff.total_seconds() - 600) < 5  # Allow 5s tolerance

    # Invalid snooze minutes
    with pytest.raises(ValueError, match="must be between 1 and 60"):
        alarm.snooze(0)
    with pytest.raises(ValueError, match="must be between 1 and 60"):
        alarm.snooze(61)

    # Dismiss one-time alarm
    alarm.dismiss()
    assert alarm.snoozed_until is None
    assert alarm.is_active is False

    # Dismiss recurring alarm
    alarm_rec = Alarm(time="09:00", is_recurring=True)
    alarm_rec.snooze(5)
    alarm_rec.dismiss()
    assert alarm_rec.snoozed_until is None
    assert alarm_rec.is_active is True  # Recurring remains active


def test_display_helpers():
    alarm_am = Alarm(time="07:05", label="Morning")
    assert alarm_am.get_display_time() == "07:05 AM"
    assert alarm_am.get_status() == "Active"

    alarm_pm = Alarm(time="19:45", label="Evening", is_active=False)
    assert alarm_pm.get_display_time() == "07:45 PM"
    assert alarm_pm.get_status() == "Inactive"

    # Snoozed status
    alarm_am.snoozed_until = "2026-06-04T07:10:00"
    assert alarm_am.get_status() == "Snoozed until 07:10"
