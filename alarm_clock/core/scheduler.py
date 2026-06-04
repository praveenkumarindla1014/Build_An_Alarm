"""
Alarm scheduler.

Handles the background polling loop for active alarms, checking them
against the current time and invoking a callback when they should fire.
"""

from __future__ import annotations

import logging
import sys
import time
from datetime import datetime
from typing import Callable, Optional

from alarm_clock.core.alarm_manager import AlarmManager
from alarm_clock.models.alarm import Alarm

logger = logging.getLogger(__name__)


def play_beep() -> None:
    """Play a premium dual-tone alarm beep sound."""
    try:
        if sys.platform == "win32":
            import winsound
            # Friendly double beep
            winsound.Beep(1200, 150)
            time.sleep(0.05)
            winsound.Beep(1200, 150)
        else:
            sys.stdout.write("\a")
            sys.stdout.flush()
    except Exception as e:
        logger.debug("Failed to play sound: %s", e)


class Scheduler:
    """Checks and fires alarms.

    Runs a polling loop, checking active alarms every tick.
    To prevent double-firing in the same minute, it tracks the last-fired minute.
    """

    def __init__(
        self,
        manager: AlarmManager,
        on_fire_callback: Optional[Callable[[Alarm], None]] = None,
        poll_interval: float = 1.0,
    ) -> None:
        """Initialize the scheduler.

        Args:
            manager: The AlarmManager to load/save alarms.
            on_fire_callback: Custom action when alarm fires. If None, uses default.
            poll_interval: Time in seconds between checks.
        """
        self.manager = manager
        self.on_fire_callback = on_fire_callback or self._default_on_fire
        self.poll_interval = poll_interval
        self._running = False
        # Map alarm_id -> minute string "YYYY-MM-DD HH:MM" to prevent double trigger
        self._last_fired_minutes: dict[str, str] = {}

    def _default_on_fire(self, alarm: Alarm) -> None:
        """Default fallback alarm action if no callback is registered."""
        print(f"\n🔔 ALARM TRIGGERED: {alarm.label} ({alarm.get_display_time()})!")
        play_beep()

    def start(self) -> None:
        """Start the scheduler loop. Blocks until stopped."""
        self._running = True
        logger.info("Scheduler started.")
        
        while self._running:
            try:
                self.tick()
                time.sleep(self.poll_interval)
            except KeyboardInterrupt:
                logger.info("Scheduler interrupted by user.")
                break
            except Exception as e:
                logger.error("Error in scheduler loop: %s", e, exc_info=True)
                time.sleep(self.poll_interval)

    def stop(self) -> None:
        """Stop the scheduler loop."""
        self._running = False
        logger.info("Scheduler stopped.")

    def tick(self) -> None:
        """Perform a single check of all active alarms."""
        current_time = datetime.now()
        current_minute_str = current_time.strftime("%Y-%m-%d %H:%M")
        
        # Load active alarms
        active_alarms = self.manager.list_alarms(active_only=True)
        
        for alarm in active_alarms:
            # Check if alarm should fire
            if alarm.should_fire(current_time):
                # Verify we haven't fired this alarm in this exact minute yet
                last_fired = self._last_fired_minutes.get(alarm.id)
                if last_fired != current_minute_str:
                    self._last_fired_minutes[alarm.id] = current_minute_str
                    try:
                        self.on_fire_callback(alarm)
                    except Exception as e:
                        logger.error(
                            "Error in alarm callback for alarm %s: %s",
                            alarm.id,
                            e,
                            exc_info=True,
                        )
