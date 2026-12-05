"""Detects rooms whose target is regularly not reached although the heating runs.

Per regulated room and local day the tracker counts the minutes in which the room
is *heated* (a known target above ``MIN_TARGET`` and a known temperature, the
window closed, the room not excluded, no vacation, off or frost mode) and, among
those, the minutes in which it is *short*: at least ``DEFICIT_LIMIT`` too cold
while its demand is at least ``DEMAND_LIMIT``. The room is flagged when the share
of short minutes is high on most of the last days. Nothing is changed
automatically; the result is only a hint with a recommendation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

MIN_TARGET = 16.0  # heated only while the target is above frost/vacation level
DEFICIT_LIMIT = 0.5  # K
DEMAND_LIMIT = 0.8
MAX_STEP = timedelta(minutes=15)  # longer gaps (restart, outage) are not counted
KEEP_DAYS = 14
WINDOW_DAYS = 7  # completed days that are judged
MIN_HEATED_MINUTES = 360.0  # days with less data neither count for nor against
SHORT_SHARE = 0.4  # share of short minutes that makes a day "short"
MIN_SHORT_DAYS = 5  # of the judged days

ADVICE_RAISE_CURVE = "raise_curve"
ADVICE_RAISE_WEIGHT = "raise_weight"
ADVICE_LOWER_TARGET = "lower_target"
SUGGESTED_WEIGHT = 2.0
MIN_CURVE_SHIFT = 1.0  # K flow shift that counts as "higher curve" without a curve number


@dataclass(frozen=True, slots=True)
class ReachSample:
    """One room in one evaluation."""

    room_id: str
    heated: bool
    deficit: float = 0.0
    demand: float = 0.0


@dataclass(slots=True)
class DayStats:
    """Minutes of one room on one day."""

    heated: float = 0.0
    short: float = 0.0
    deficit: float = 0.0  # sum of deficit * minutes over the short minutes

    def to_dict(self) -> dict[str, float]:
        """Serialize."""
        return {"heated": self.heated, "short": self.short, "deficit": self.deficit}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DayStats:
        """Restore."""
        return cls(
            heated=float(data.get("heated", 0.0)),
            short=float(data.get("short", 0.0)),
            deficit=float(data.get("deficit", 0.0)),
        )


@dataclass(frozen=True, slots=True)
class RoomReachability:
    """Verdict for one room.

    ``advice`` is only set while the room is flagged. ``suggestion`` is the curve
    number increase (raise_curve, may be None), the weight (raise_weight) or the
    comfort target (lower_target).
    """

    room_id: str
    unreachable: bool = False
    short_share: float | None = None  # over the judged days, None without data
    short_deficit: float | None = None  # mean deficit in K while short
    advice: str | None = None
    suggestion: float | None = None


class ReachabilityTracker:
    """Collects the daily statistics of all rooms."""

    def __init__(self) -> None:
        self.days: dict[str, dict[date, DayStats]] = {}
        self._last: datetime | None = None

    def update(self, now: datetime, samples: list[ReachSample]) -> None:
        """Feed one evaluation; the time since the previous one is attributed to it."""
        last, self._last = self._last, now
        if last is None or now <= last:
            return
        minutes = min(now - last, MAX_STEP).total_seconds() / 60
        today = now.date()
        for sample in samples:
            if not sample.heated:
                continue
            stats = self.days.setdefault(sample.room_id, {}).setdefault(today, DayStats())
            stats.heated += minutes
            if sample.deficit >= DEFICIT_LIMIT and sample.demand >= DEMAND_LIMIT:
                stats.short += minutes
                stats.deficit += sample.deficit * minutes
        oldest = today - timedelta(days=KEEP_DAYS - 1)
        for room_days in self.days.values():
            for day in [d for d in room_days if d < oldest]:
                del room_days[day]

    def assess(self, room_id: str, today: date) -> RoomReachability:
        """Verdict without advice over the last completed days before ``today``."""
        room_days = self.days.get(room_id, {})
        judged = [
            stats
            for offset in range(1, WINDOW_DAYS + 1)
            if (stats := room_days.get(today - timedelta(days=offset))) is not None
            and stats.heated >= MIN_HEATED_MINUTES
        ]
        if not judged:
            return RoomReachability(room_id)
        heated = sum(s.heated for s in judged)
        short = sum(s.short for s in judged)
        short_days = sum(1 for s in judged if s.short / s.heated >= SHORT_SHARE)
        return RoomReachability(
            room_id,
            unreachable=short_days >= MIN_SHORT_DAYS,
            short_share=short / heated,
            short_deficit=sum(s.deficit for s in judged) / short if short else None,
        )

    def forget(self, room_id: str | None = None) -> None:
        """Drop one room or everything."""
        if room_id is None:
            self.days.clear()
        else:
            self.days.pop(room_id, None)

    def to_dict(self) -> dict[str, Any]:
        """Serialize."""
        return {
            room_id: {day.isoformat(): stats.to_dict() for day, stats in room_days.items()}
            for room_id, room_days in self.days.items()
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> ReachabilityTracker:
        """Restore."""
        tracker = cls()
        for room_id, room_days in (data or {}).items():
            if not isinstance(room_days, dict):
                continue
            restored: dict[date, DayStats] = {}
            for key, stats in room_days.items():
                try:
                    restored[date.fromisoformat(key)] = DayStats.from_dict(stats)
                except TypeError, ValueError, AttributeError:
                    continue
            if restored:
                tracker.days[str(room_id)] = restored
        return tracker


def advise(
    verdict: RoomReachability,
    *,
    weight: float,
    comfort: float,
    curve: dict[str, Any] | None,
) -> RoomReachability:
    """Add the recommendation to a flagged room.

    ``curve`` is ``CurveAdvisor.summary``. A higher curve is recommended when its
    suggested curve number exceeds the set one (or, without a set number, when the
    flow should be raised by ``MIN_CURVE_SHIFT``). Otherwise a weight of at most 1
    is raised, and only then the comfort target is lowered by the mean deficit.
    """
    if not verdict.unreachable:
        return verdict
    advice: str
    suggestion: float | None
    raise_by = _curve_raise(curve)
    if raise_by is not None:
        advice, suggestion = ADVICE_RAISE_CURVE, raise_by or None
    elif weight <= 1.0:
        advice, suggestion = ADVICE_RAISE_WEIGHT, SUGGESTED_WEIGHT
    else:
        advice = ADVICE_LOWER_TARGET
        suggestion = round((comfort - (verdict.short_deficit or DEFICIT_LIMIT)) * 2) / 2
    return RoomReachability(
        verdict.room_id,
        True,
        verdict.short_share,
        verdict.short_deficit,
        advice,
        suggestion,
    )


def _curve_raise(curve: dict[str, Any] | None) -> float | None:
    """Curve number increase (0.0 if unknown) when the advisor wants a higher curve."""
    if not curve or not curve.get("ready"):
        return None
    setting, suggested = curve.get("curve_setting"), curve.get("suggested_setting")
    if setting and suggested is not None:
        return round(suggested - setting, 1) if suggested > setting else None
    shift = curve.get("shift")
    return 0.0 if not setting and shift is not None and shift >= MIN_CURVE_SHIFT else None
