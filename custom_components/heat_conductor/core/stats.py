"""Daily start and runtime counters."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any


@dataclass(frozen=True, slots=True)
class RuntimeSnapshot:
    """Counters of the current local day."""

    starts: int
    runtime: timedelta


class DailyRuntime:
    """Counts off->on transitions and on-time per local calendar day."""

    def __init__(self, carry_over: bool = False) -> None:
        # carry_over: something already on at midnight counts as a start of the new day.
        self.carry_over = carry_over
        self.day: date | None = None
        self.starts = 0
        self.on_seconds = 0.0
        self._last_on: bool | None = None
        self._last_update: datetime | None = None

    def update(self, now: datetime, is_on: bool | None) -> RuntimeSnapshot:
        """Feed the current state; now must be timezone-aware local time."""
        if self.day != now.date():
            if self.day is not None and self._last_update is not None:
                self._last_update = datetime.combine(now.date(), time.min, now.tzinfo)
            self.day = now.date()
            self.starts = 1 if self.carry_over and self._last_on else 0
            self.on_seconds = 0.0

        if self._last_on and self._last_update is not None and now > self._last_update:
            self.on_seconds += (now - self._last_update).total_seconds()
        if is_on and self._last_on is False:
            self.starts += 1

        if is_on is not None:
            self._last_on = is_on
        self._last_update = now
        return self.snapshot()

    def snapshot(self) -> RuntimeSnapshot:
        """Return the current counters."""
        return RuntimeSnapshot(self.starts, timedelta(seconds=self.on_seconds))

    def to_dict(self) -> dict[str, Any]:
        """Serialize counters."""
        return {
            "day": self.day.isoformat() if self.day else None,
            "starts": self.starts,
            "on_seconds": self.on_seconds,
        }

    def restore(self, data: dict[str, Any]) -> None:
        """Restore counters saved by to_dict (only for the same day)."""
        try:
            self.day = date.fromisoformat(data["day"]) if data.get("day") else None
        except TypeError, ValueError:
            return
        self.starts = int(data.get("starts", 0))
        self.on_seconds = float(data.get("on_seconds", 0.0))


@dataclass(frozen=True, slots=True)
class ReleaseSnapshot:
    """Release lengths of the current local day."""

    longest: timedelta  # incl. a running release, counted from its real start
    max_burner_starts: int  # most burner starts within one release, incl. a running one
    running: timedelta | None  # length of the release that is on right now


class ReleaseTracker:
    """Length and burner starts of releases (a release is one on-phase of the request)."""

    def __init__(self) -> None:
        self.day: date | None = None
        # Releases that ended today.
        self.longest_seconds = 0.0
        self.max_burner_starts = 0
        # The release that is on now (it may have started on an earlier day).
        self.started_at: datetime | None = None
        self.burner_starts = 0

    def update(self, now: datetime, release_on: bool, burner_starts: int) -> ReleaseSnapshot:
        """Feed the current release state; now must be timezone-aware local time."""
        if self.day != now.date():
            self.day = now.date()
            self.longest_seconds = 0.0
            self.max_burner_starts = 0
        if release_on:
            if self.started_at is None:
                self.started_at = now
            self.burner_starts = max(self.burner_starts, burner_starts)
        elif self.started_at is not None:
            self.longest_seconds = max(
                self.longest_seconds, (now - self.started_at).total_seconds()
            )
            self.max_burner_starts = max(self.max_burner_starts, self.burner_starts)
            self.started_at = None
            self.burner_starts = 0
        return self.snapshot(now)

    def snapshot(self, now: datetime) -> ReleaseSnapshot:
        """Return today's values including a release that is still running."""
        running = (
            timedelta(seconds=max((now - self.started_at).total_seconds(), 0.0))
            if self.started_at is not None
            else None
        )
        longest = timedelta(seconds=self.longest_seconds)
        return ReleaseSnapshot(
            longest=max(longest, running) if running is not None else longest,
            max_burner_starts=max(self.max_burner_starts, self.burner_starts),
            running=running,
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize state."""
        return {
            "day": self.day.isoformat() if self.day else None,
            "longest_seconds": self.longest_seconds,
            "max_burner_starts": self.max_burner_starts,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "burner_starts": self.burner_starts,
        }

    def restore(self, data: dict[str, Any] | None) -> None:
        """Restore state saved by to_dict."""
        if not data:
            return
        try:
            self.day = date.fromisoformat(data["day"]) if data.get("day") else None
            self.started_at = (
                datetime.fromisoformat(data["started_at"]) if data.get("started_at") else None
            )
        except TypeError, ValueError:
            return
        self.longest_seconds = float(data.get("longest_seconds", 0.0))
        self.max_burner_starts = int(data.get("max_burner_starts", 0))
        self.burner_starts = int(data.get("burner_starts", 0))
