"""Route each AI or navigator primitive through Safety(motor).execute(action, readings).
Supply a mapping of logical directions to Reading or None, refreshed each tick.
Times use monotonic seconds. Turns require verified swept clearance on that side.
No rear coverage is defined, so reverse is inhibited. No result implies arrival.
Call stop() at mission exit. Only an operator should call reset().
"""

from dataclasses import dataclass
from enum import Enum
from threading import RLock, Timer
from time import monotonic
from typing import Protocol


@dataclass(frozen=True)
class Reading:
    cm: float
    timestamp: float


class DistanceSensor(Protocol):
    def read(self) -> Reading | None: ...


@dataclass
class MockDistanceSensor:
    reading: Reading | None = None

    def read(self):
        return self.reading


class Status(Enum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    FAILURE = "sensor_failure"
    EMERGENCY = "emergency_stop"


def finite(x):
    return type(x) in (float, int) and abs(x) < float("inf")


class Safety:
    directions = {
        "forward": "front",
        "left": "left",
        "right": "right",
        "search": "right",
    }

    def __init__(self, motor, threshold=30, max_age=0.5, clock=monotonic):
        if not all(finite(x) and x > 0 for x in (threshold, max_age)):
            raise ValueError("Expected positive finite limits")
        self.motor = motor
        self.threshold = threshold
        self.max_age = max_age
        self.clock = clock
        self._lock = RLock()
        self._latched = False
        self._timer = None

    def _check(self, action, reading):
        if self._latched:
            return Status.EMERGENCY
        if action == "stop":
            return Status.NORMAL
        if (
            not isinstance(reading, Reading)
            or not finite(reading.cm)
            or reading.cm <= 0
            or not finite(reading.timestamp)
        ):
            return Status.FAILURE
        if not 0 <= self.clock() - reading.timestamp < self.max_age:
            return Status.FAILURE
        return Status.BLOCKED if reading.cm <= self.threshold else Status.NORMAL

    def evaluate(self, action, readings):
        """Inspect without moving. Use execute for enforcement."""
        with self._lock:
            return self._check(action, self._reading(action, readings))

    def _reading(self, action, readings):
        direction = self.directions.get(action)
        return readings.get(direction) if direction and readings else None

    def stop(self):
        with self._lock:
            if self._timer:
                self._timer.cancel()
                self._timer = None
            self.motor.stop()

    def emergency_stop(self):
        with self._lock:
            self._latched = True
            self.stop()

    def reset(self):
        with self._lock:
            self.stop()
            self._latched = False

    def execute(self, action, readings, speed=0.3, *, deadline=None):
        """Authorize one short movement, expiring even if the next update stalls."""
        with self._lock:
            try:
                reading = self._reading(action, readings)
                state = self._check(action, reading)
                if state != Status.NORMAL or action == "stop":
                    self.stop()
                    return state
                if not finite(speed) or not 0 < speed <= 1:
                    raise ValueError("Expected positive speed up to 1")
                expiry = reading.timestamp + self.max_age
                if deadline is not None:
                    if not finite(deadline):
                        raise ValueError("Invalid deadline")
                    expiry = min(expiry, deadline)
                remaining = expiry - self.clock()
                if remaining <= 0:
                    self.stop()
                    return Status.FAILURE
                if self._timer:
                    self._timer.cancel()

                def expire():
                    with self._lock:
                        if self._timer is timer:
                            self.stop()

                timer = Timer(remaining, expire)
                timer.daemon = True
                self._timer = timer
                timer.start()
                getattr(self.motor, "right" if action == "search" else action)(speed)
                return state
            except BaseException:
                self.stop()
                raise
