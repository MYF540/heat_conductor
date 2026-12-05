"""Detect rooms that stay cold although the boiler is released."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from .demand import PROBLEM_DEVICE_UNAVAILABLE, RoomDemand, RoomInput
from .models import ControlParams, RoomKind, RoomStatus

# Longest gap that counts as release time (a stalled evaluation must not inflate it).
MAX_STEP = timedelta(minutes=10)


@dataclass(slots=True)
class _Track:
    lowest: float
    released: timedelta = timedelta(0)
    flagged: bool = False


class ResponseTracker:
    """Flags rooms whose temperature does not rise during long releases.

    Not persisted: a restart starts the observation anew.
    """

    def __init__(self) -> None:
        self._tracks: dict[str, _Track] = {}
        self._last: datetime | None = None

    def update(
        self,
        now: datetime,
        rooms: tuple[RoomDemand, ...],
        by_id: dict[str, RoomInput],
        release_on: bool,
        params: ControlParams,
    ) -> frozenset[str]:
        """Advance the observation; return the ids of rooms that do not respond."""
        step = min(now - self._last, MAX_STEP) if self._last is not None else timedelta(0)
        self._last = now
        limit = params.immediate_start_deficit
        if params.no_response_time <= timedelta(0):
            self._tracks.clear()
            return frozenset()
        seen: set[str] = set()
        for room in rooms:
            if (
                room.kind is not RoomKind.REGULATED
                or room.demand is None
                or room.weight <= 0
                or PROBLEM_DEVICE_UNAVAILABLE in room.problems
                or room.status is RoomStatus.WINDOW_OPEN
                or by_id[room.room_id].solar_active
                or room.deficit is None
                or room.temperature is None
            ):
                continue
            track = self._tracks.get(room.room_id)
            if track is None:
                if room.deficit >= limit:
                    self._tracks[room.room_id] = _Track(room.temperature)
                    seen.add(room.room_id)
                continue
            if (
                room.deficit < limit / 2
                or room.temperature >= track.lowest + params.no_response_rise
            ):
                del self._tracks[room.room_id]
                continue
            seen.add(room.room_id)
            track.lowest = min(track.lowest, room.temperature)
            if release_on and room.deficit >= limit:
                track.released += step
            if track.released >= params.no_response_time:
                track.flagged = True
        for room_id in set(self._tracks) - seen:
            del self._tracks[room_id]
        return frozenset(room_id for room_id, t in self._tracks.items() if t.flagged)
