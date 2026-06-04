"""Unit tests for the JsonStorage class."""

# pyrefly: ignore [missing-import]
import json
# pyrefly: ignore [missing-import]
import pytest
from pathlib import Path
from alarm_clock.storage.json_storage import JsonStorage, StorageError
from alarm_clock.models.alarm import Alarm


def test_storage_initialization(tmp_path):
    filepath = tmp_path / "alarms.json"
    assert not filepath.exists()

    storage = JsonStorage(filepath=filepath)
    assert filepath.exists()

    # Verify default empty state
    data = storage.load_alarms()
    assert data == []


def test_save_and_load_alarms(tmp_path):
    filepath = tmp_path / "alarms.json"
    storage = JsonStorage(filepath=filepath)

    alarms = [
        Alarm(time="08:00", label="Breakfast"),
        Alarm(time="12:30", label="Lunch", is_recurring=True),
    ]

    storage.save_alarms(alarms)

    # Read raw JSON to verify structure
    with open(filepath, "r", encoding="utf-8") as f:
        raw_data = json.load(f)
    assert raw_data["version"] == 1
    assert len(raw_data["alarms"]) == 2
    assert raw_data["alarms"][0]["label"] == "Breakfast"

    # Reload using storage API
    loaded_dicts = storage.load_alarms()
    assert len(loaded_dicts) == 2
    assert loaded_dicts[0]["time"] == "08:00"
    assert loaded_dicts[1]["label"] == "Lunch"
    assert loaded_dicts[1]["is_recurring"] is True


def test_clear_storage(tmp_path):
    filepath = tmp_path / "alarms.json"
    storage = JsonStorage(filepath=filepath)

    alarms = [Alarm(time="08:00")]
    storage.save_alarms(alarms)
    assert len(storage.load_alarms()) == 1

    storage.clear()
    assert len(storage.load_alarms()) == 0


def test_corrupt_file_recovery(tmp_path):
    filepath = tmp_path / "alarms.json"
    storage = JsonStorage(filepath=filepath)

    # Manually write invalid JSON to the file
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("{invalid_json:")

    # Loading should handle JSONDecodeError, create backup and reset file
    loaded = storage.load_alarms()
    assert loaded == []
    assert filepath.exists()

    # Check that backup file was created
    corrupt_backup = filepath.with_suffix(".json.corrupt")
    assert corrupt_backup.exists()
    with open(corrupt_backup, "r", encoding="utf-8") as f:
        assert f.read() == "{invalid_json:"


def test_invalid_structure_recovery(tmp_path):
    filepath = tmp_path / "alarms.json"
    storage = JsonStorage(filepath=filepath)

    # Write JSON that doesn't have the correct schema
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump({"not_alarms": []}, f)

    # Loading should reset to empty list since "alarms" key is missing
    loaded = storage.load_alarms()
    assert loaded == []
