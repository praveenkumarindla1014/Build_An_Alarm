"""
JSON file storage for alarm persistence.

Provides thread-safe, atomic read/write operations for storing
alarms in a local JSON file. Uses write-to-temp-then-rename
strategy to prevent data corruption.
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from alarm_clock.models.alarm import Alarm

logger = logging.getLogger(__name__)

# Default storage file path (relative to working directory)
DEFAULT_STORAGE_PATH = "alarms.json"
STORAGE_VERSION = 1


class StorageError(Exception):
    """Raised when a storage operation fails."""


class JsonStorage:
    """Thread-safe JSON file storage for alarm data.

    Uses atomic writes (write to temp file, then rename) to prevent
    data corruption from crashes or power loss. All public methods
    are thread-safe via an internal lock.

    Attributes:
        filepath: Path to the JSON storage file.
    """

    def __init__(self, filepath: str | Path = DEFAULT_STORAGE_PATH) -> None:
        """Initialize the JSON storage.

        Args:
            filepath: Path to the JSON file. Created if it doesn't exist.
        """
        self.filepath = Path(filepath).resolve()
        self._lock = threading.Lock()
        self._ensure_file_exists()

    def _ensure_file_exists(self) -> None:
        """Create the storage file with empty data if it doesn't exist."""
        if not self.filepath.exists():
            logger.info("Creating new storage file: %s", self.filepath)
            self._write_raw(self._empty_data())

    @staticmethod
    def _empty_data() -> dict:
        """Return the default empty data structure.

        Returns:
            Dictionary with version and empty alarms list.
        """
        return {"version": STORAGE_VERSION, "alarms": []}

    # ── Public API ──────────────────────────────────────────────────────

    def load_alarms(self) -> list[dict]:
        """Load all alarms from the JSON file.

        Returns:
            List of alarm dictionaries.

        Raises:
            StorageError: If the file cannot be read or parsed.
        """
        with self._lock:
            return self._read_alarms()

    def save_alarms(self, alarms: list["Alarm"]) -> None:
        """Save all alarms to the JSON file (full overwrite).

        Uses atomic write to prevent corruption.

        Args:
            alarms: List of Alarm objects to persist.

        Raises:
            StorageError: If the file cannot be written.
        """
        data = {
            "version": STORAGE_VERSION,
            "alarms": [alarm.to_dict() for alarm in alarms],
        }
        with self._lock:
            self._write_atomic(data)

    def clear(self) -> None:
        """Clear all alarms from storage."""
        with self._lock:
            self._write_atomic(self._empty_data())
        logger.info("Storage cleared.")

    # ── Private Helpers ─────────────────────────────────────────────────

    def _read_alarms(self) -> list[dict]:
        """Read and parse the JSON file (not thread-safe — caller must hold lock).

        Returns:
            List of alarm dictionaries.

        Raises:
            StorageError: If the file is missing, corrupt, or unreadable.
        """
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Validate structure
            if not isinstance(data, dict) or "alarms" not in data:
                logger.warning("Invalid storage format. Resetting to empty.")
                self._write_raw(self._empty_data())
                return []

            # Version migration placeholder
            file_version = data.get("version", 0)
            if file_version < STORAGE_VERSION:
                logger.info(
                    "Migrating storage from v%d to v%d",
                    file_version,
                    STORAGE_VERSION,
                )
                data["version"] = STORAGE_VERSION
                self._write_raw(data)

            return data["alarms"]

        except FileNotFoundError:
            logger.warning("Storage file not found. Creating new one.")
            self._write_raw(self._empty_data())
            return []
        except json.JSONDecodeError as e:
            logger.error("Corrupt storage file: %s. Resetting to empty.", e)
            # Back up the corrupt file before resetting
            self._backup_corrupt_file()
            self._write_raw(self._empty_data())
            return []
        except OSError as e:
            raise StorageError(f"Failed to read storage file: {e}") from e

    def _write_atomic(self, data: dict) -> None:
        """Write data to file atomically using temp file + rename.

        Args:
            data: Dictionary to serialize as JSON.

        Raises:
            StorageError: If the write operation fails.
        """
        try:
            # Write to a temporary file in the same directory
            dir_path = self.filepath.parent
            fd, tmp_path = tempfile.mkstemp(
                suffix=".tmp",
                prefix="alarms_",
                dir=str(dir_path),
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                    f.flush()
                    os.fsync(f.fileno())

                # Atomic rename (on Windows, need to remove target first)
                if os.name == "nt" and self.filepath.exists():
                    os.replace(tmp_path, str(self.filepath))
                else:
                    os.rename(tmp_path, str(self.filepath))

                logger.debug("Storage file written successfully.")
            except Exception:
                # Clean up temp file on failure
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
                raise
        except OSError as e:
            raise StorageError(f"Failed to write storage file: {e}") from e

    def _write_raw(self, data: dict) -> None:
        """Write data directly to the file (used for initial creation).

        Args:
            data: Dictionary to serialize as JSON.
        """
        try:
            self.filepath.parent.mkdir(parents=True, exist_ok=True)
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except OSError as e:
            raise StorageError(f"Failed to write storage file: {e}") from e

    def _backup_corrupt_file(self) -> None:
        """Create a backup of the corrupt storage file before resetting."""
        try:
            backup_path = self.filepath.with_suffix(".json.corrupt")
            if self.filepath.exists():
                import shutil
                shutil.copy2(str(self.filepath), str(backup_path))
                logger.info("Corrupt file backed up to: %s", backup_path)
        except OSError as e:
            logger.warning("Failed to backup corrupt file: %s", e)

    def __repr__(self) -> str:
        return f"JsonStorage(filepath={self.filepath!r})"
