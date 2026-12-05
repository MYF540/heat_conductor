"""Shutter control: close in frost, reopen only what we closed, stay quiet at night.

Per room and cover the controller decides a wish (open or closed) from the smoothed
outdoor temperature with hysteresis, the wind, the sun on the facade and the night:
when frost is expected overnight, the shutters close in the evening and then nothing
moves until morning. A cover is only reopened if we closed it, and a cover that is
moved by hand is left alone until the frost event is over.
"""

from __future__ import annotations

from copy import copy
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from enum import StrEnum
from typing import Any

from .outdoor import ExponentialSmoother
from .sleep import SleepState

POSITION_TOLERANCE = 5.0  # percent
SETTLE_TIME = timedelta(minutes=3)
RATE_LIMIT = timedelta(minutes=10)
SUN_STABLE = timedelta(minutes=10)
WIND_HORIZON = timedelta(hours=12)
MAX_SLEEP_EXTENSION = timedelta(hours=3)
OPEN_POSITION = 100.0
# The evening closing may come this late after the evening time, not later.
LATE_CLOSE = timedelta(hours=1)


class ShutterWish(StrEnum):
    """What the room wants its shutters to be."""

    OPEN = "open"
    CLOSED = "closed"
    HOLD = "hold"


class ShutterReason(StrEnum):
    """Why a room or cover is in its state."""

    FROST = "frost"
    WARM = "warm"
    EVENING_FROST = "evening_frost"
    QUIET = "quiet"
    SUN = "sun"
    WINDOW_OPEN = "window_open"
    MANUAL = "manual"
    DISABLED = "disabled"
    NO_DATA = "no_data"
    NOT_OURS = "not_ours"
    UNAVAILABLE = "unavailable"
    IDLE = "idle"


@dataclass(frozen=True, slots=True)
class ShutterParams:
    """Global defaults and tuning of the shutter control."""

    default_close_temp: float = 0.0
    default_open_temp: float = 3.0
    default_evening: int = 20 * 60  # minute of day
    default_morning: int = 7 * 60
    default_close_position: float = 0.0
    wind_threshold: float = 30.0  # km/h
    wind_offset: float = 1.5  # K
    sun_min_elevation: float = 10.0
    sun_azimuth_tolerance: float = 70.0
    sun_min_ratio: float = 0.3
    smoothing: timedelta = timedelta(minutes=30)


@dataclass(frozen=True, slots=True)
class CoverInput:
    """One cover as reported by Home Assistant."""

    entity_id: str
    position: float | None
    moving: bool = False
    available: bool = True


@dataclass(frozen=True, slots=True)
class ShutterRoomInput:
    """The shutters of a room."""

    room_id: str
    covers: tuple[CoverInput, ...] = ()
    window_open: bool = False
    facade_azimuth: float | None = None


@dataclass(frozen=True, slots=True)
class ForecastPoint:
    """One hourly forecast value."""

    when: datetime
    temperature: float | None = None
    wind_speed: float | None = None  # km/h


@dataclass(frozen=True, slots=True)
class ShutterEnvironment:
    """Everything outside the room that the decision depends on."""

    now: datetime
    outdoor: float | None = None
    forecast: tuple[ForecastPoint, ...] = ()
    sun_elevation: float | None = None
    sun_azimuth: float | None = None
    solar_ratio: float | None = None
    sleep: SleepState = field(default_factory=SleepState)


@dataclass(frozen=True, slots=True)
class ShutterCommand:
    """Move a cover to a position (0 closed, 100 open)."""

    entity_id: str
    position: float


@dataclass(frozen=True, slots=True)
class CoverDecision:
    """Status of one cover."""

    entity_id: str
    reason: ShutterReason
    position: float | None = None
    closed_by_us: bool = False
    saved_position: float | None = None
    target: float | None = None  # position of the command, planned or sent


@dataclass(frozen=True, slots=True)
class RoomShutterDecision:
    """Decision for one room."""

    room_id: str
    wish: ShutterWish
    reason: ShutterReason
    quiet_until: datetime | None
    effective_close_temp: float
    covers: tuple[CoverDecision, ...] = ()
    commands: tuple[ShutterCommand, ...] = ()


@dataclass(slots=True)
class CoverState:
    """What we remember about one cover (persisted)."""

    saved_position: float | None = None  # position before we closed it
    closed_by_us: bool = False
    commanded_position: float | None = None
    commanded_at: datetime | None = None
    reopening: bool = False  # the reopen command is on its way
    released: bool = False  # moved by hand: hands off until the frost is over
    not_ours: bool = False  # was already closed: never reopen it

    def to_dict(self) -> dict[str, Any]:
        """Serialize."""
        return {
            "saved_position": self.saved_position,
            "closed_by_us": self.closed_by_us,
            "commanded_position": self.commanded_position,
            "commanded_at": _iso(self.commanded_at),
            "reopening": self.reopening,
            "released": self.released,
            "not_ours": self.not_ours,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CoverState:
        """Restore, falling back to defaults."""
        return cls(
            saved_position=_float(data.get("saved_position"), None),
            closed_by_us=bool(data.get("closed_by_us", False)),
            commanded_position=_float(data.get("commanded_position"), None),
            commanded_at=_parse(data.get("commanded_at")),
            reopening=bool(data.get("reopening", False)),
            released=bool(data.get("released", False)),
            not_ours=bool(data.get("not_ours", False)),
        )


@dataclass(slots=True)
class ShutterRuntime:
    """Settings and runtime state of the shutters of one room (persisted)."""

    close_temp: float
    open_temp: float
    evening: int
    morning: int
    close_position: float
    enabled: bool = True
    use_sun: bool = True
    wish: ShutterWish = ShutterWish.HOLD
    temp_wish: ShutterWish = ShutterWish.HOLD  # from the temperature alone (hysteresis)
    quiet_until: datetime | None = None
    night_close_at: datetime | None = None  # frost expected: closing decided in the evening
    sun_active: bool = False  # sun on the facade, stable for a while
    sun_candidate: bool = False
    sun_since: datetime | None = None
    covers: dict[str, CoverState] = field(default_factory=dict)

    @classmethod
    def from_params(cls, params: ShutterParams) -> ShutterRuntime:
        """Create with the global defaults."""
        return cls(
            close_temp=params.default_close_temp,
            open_temp=params.default_open_temp,
            evening=params.default_evening,
            morning=params.default_morning,
            close_position=params.default_close_position,
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize."""
        return {
            "close_temp": self.close_temp,
            "open_temp": self.open_temp,
            "evening": self.evening,
            "morning": self.morning,
            "close_position": self.close_position,
            "enabled": self.enabled,
            "use_sun": self.use_sun,
            "wish": self.wish.value,
            "temp_wish": self.temp_wish.value,
            "quiet_until": _iso(self.quiet_until),
            "night_close_at": _iso(self.night_close_at),
            "sun_active": self.sun_active,
            "sun_candidate": self.sun_candidate,
            "sun_since": _iso(self.sun_since),
            "covers": {entity_id: s.to_dict() for entity_id, s in self.covers.items()},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any], params: ShutterParams) -> ShutterRuntime:
        """Restore, falling back to defaults."""
        runtime = cls(
            close_temp=_float(data.get("close_temp"), params.default_close_temp),
            open_temp=_float(data.get("open_temp"), params.default_open_temp),
            evening=_int(data.get("evening"), params.default_evening),
            morning=_int(data.get("morning"), params.default_morning),
            close_position=_float(data.get("close_position"), params.default_close_position),
            enabled=bool(data.get("enabled", True)),
            use_sun=bool(data.get("use_sun", True)),
            wish=_wish(data.get("wish")),
            temp_wish=_wish(data.get("temp_wish")),
            quiet_until=_parse(data.get("quiet_until")),
            night_close_at=_parse(data.get("night_close_at")),
            sun_active=bool(data.get("sun_active", False)),
            sun_candidate=bool(data.get("sun_candidate", False)),
            sun_since=_parse(data.get("sun_since")),
        )
        for entity_id, state in (data.get("covers") or {}).items():
            runtime.covers[entity_id] = CoverState.from_dict(state)
        return runtime


class ShutterController:
    """Decides the shutters of all rooms."""

    def __init__(self, params: ShutterParams | None = None) -> None:
        self.params = params or ShutterParams()
        self.smoother = ExponentialSmoother(self.params.smoothing)

    def update_params(self, params: ShutterParams) -> None:
        """Apply changed parameters without losing the smoothed value."""
        self.params = params
        value, at = self.smoother.value, self.smoother.updated_at
        self.smoother = ExponentialSmoother(params.smoothing)
        self.smoother.value, self.smoother.updated_at = value, at

    def evaluate(
        self,
        rooms: tuple[ShutterRoomInput, ...],
        env: ShutterEnvironment,
        runtimes: dict[str, ShutterRuntime],
        active: bool,
    ) -> tuple[RoomShutterDecision, ...]:
        """Decide all rooms; commands only if active (cover memory then stays untouched)."""
        smoothed = self.smoother.update(env.outdoor, env.now)
        if env.outdoor is None:
            smoothed = None
        offset = self._wind_offset(env)
        return tuple(
            self._room(room, runtimes[room.room_id], env, smoothed, offset, active)
            for room in rooms
        )

    # -- one room -------------------------------------------------------------

    def _room(
        self,
        room: ShutterRoomInput,
        rt: ShutterRuntime,
        env: ShutterEnvironment,
        smoothed: float | None,
        offset: float,
        active: bool,
    ) -> RoomShutterDecision:
        now = env.now
        close_eff = rt.close_temp + offset
        open_eff = max(rt.open_temp + offset, close_eff)

        def result(
            wish: ShutterWish,
            reason: ShutterReason,
            quiet_until: datetime | None = None,
            covers: tuple[CoverDecision, ...] | None = None,
            commands: tuple[ShutterCommand, ...] = (),
        ) -> RoomShutterDecision:
            if covers is None:
                covers = tuple(_cover_status(c, rt, reason) for c in room.covers)
            return RoomShutterDecision(
                room.room_id, wish, reason, quiet_until, close_eff, covers, commands
            )

        if not rt.enabled:
            return result(rt.wish, ShutterReason.DISABLED)
        self._track_sun(room, env, rt)
        if smoothed is None:
            return result(rt.wish, ShutterReason.NO_DATA)

        quiet_end = self._quiet_end(rt, env.sleep, now)
        if quiet_end is None:
            rt.quiet_until = None
            rt.night_close_at = None
            night_end, evening_started = _night_end(now, rt, env)
            frost = night_end is not None and self._frost_expected(
                env, smoothed, close_eff, night_end
            )
            if evening_started or (frost and _is_dusk(now, env)):
                # Dusk starts the night early only to close against frost.
                rt.quiet_until = quiet_end = night_end
                # Close only near the start of the night, never deep in it (e.g. after
                # a restart at 3 am), so nobody is woken.
                late = now - _occurrence(now, rt.evening, past=True) > LATE_CLOSE
                if frost and not (evening_started and late):
                    rt.temp_wish = ShutterWish.CLOSED
                    rt.night_close_at = now

        if quiet_end is not None:
            # Quiet: nothing moves, except a closing decided in the evening that is still due.
            frost_night = rt.night_close_at is not None
            wish = ShutterWish.CLOSED if frost_night else rt.wish
            reason = ShutterReason.EVENING_FROST if frost_night else ShutterReason.QUIET
            allow_open = False
        else:
            if smoothed < close_eff:
                rt.temp_wish = ShutterWish.CLOSED
            elif smoothed > open_eff:
                rt.temp_wish = ShutterWish.OPEN
            if rt.use_sun and rt.sun_active:
                wish = ShutterWish.OPEN
                reason = ShutterReason.SUN
                if rt.temp_wish is ShutterWish.OPEN:
                    reason = ShutterReason.WARM
            else:
                wish = rt.temp_wish
                reason = {
                    ShutterWish.CLOSED: ShutterReason.FROST,
                    ShutterWish.OPEN: ShutterReason.WARM,
                    ShutterWish.HOLD: ShutterReason.IDLE,
                }[wish]
            allow_open = True
        rt.wish = wish
        if wish is ShutterWish.CLOSED and room.window_open:
            reason = ShutterReason.WINDOW_OPEN

        covers: list[CoverDecision] = []
        commands: list[ShutterCommand] = []
        for cover in room.covers:
            state = copy(rt.covers.get(cover.entity_id) or CoverState())
            allow_close = not room.window_open and (
                quiet_end is None or _closing_due(state, rt.night_close_at)
            )
            command, cover_reason = self._plan_cover(
                cover, state, rt, now, wish, allow_open, allow_close
            )
            if active:
                rt.covers[cover.entity_id] = state
                if command is not None:
                    commands.append(command)
            covers.append(
                CoverDecision(
                    cover.entity_id,
                    cover_reason or reason,
                    cover.position,
                    state.closed_by_us,
                    state.saved_position,
                    command.position if command else None,
                )
            )
        return result(wish, reason, quiet_end, tuple(covers), tuple(commands))

    # -- covers ---------------------------------------------------------------

    def _plan_cover(
        self,
        cover: CoverInput,
        state: CoverState,
        rt: ShutterRuntime,
        now: datetime,
        wish: ShutterWish,
        allow_open: bool,
        allow_close: bool,
    ) -> tuple[ShutterCommand | None, ShutterReason | None]:
        """Update the cover memory in place and return a command and a cover reason."""
        if not cover.available:
            return None, ShutterReason.UNAVAILABLE
        if cover.position is None:
            return None, ShutterReason.NO_DATA
        position = cover.position

        # The frost event is over: hand the cover back to the automation.
        if (state.released or state.not_ours) and rt.temp_wish is ShutterWish.OPEN:
            state.released = state.not_ours = False

        if state.commanded_position is not None and state.commanded_at is not None:
            settled = not cover.moving and now - state.commanded_at >= SETTLE_TIME
            if settled and abs(position - state.commanded_position) > POSITION_TOLERANCE:
                # Moved by hand (or the command got lost): forget our closing.
                state.released = True
                _forget(state)
            elif settled and state.reopening:
                _forget(state)  # handed back
        if state.released:
            return None, ShutterReason.MANUAL
        if state.not_ours:
            return None, ShutterReason.NOT_OURS

        if wish is ShutterWish.CLOSED:
            if not allow_close:
                return None, None
            if state.closed_by_us and not state.reopening:
                return None, None
            if not state.closed_by_us:
                if position <= rt.close_position + POSITION_TOLERANCE:
                    state.not_ours = True
                    return None, ShutterReason.NOT_OURS
                state.saved_position = position
                state.closed_by_us = True
            state.reopening = False
            target = rt.close_position
        elif wish is ShutterWish.OPEN:
            if not allow_open or not state.closed_by_us or state.reopening:
                return None, None
            target = state.saved_position if state.saved_position is not None else OPEN_POSITION
            if abs(position - target) <= POSITION_TOLERANCE:
                _forget(state)  # it is back already
                return None, None
            state.reopening = True
        else:
            return None, None

        if (
            state.commanded_at is not None
            and state.commanded_position == target
            and now - state.commanded_at < RATE_LIMIT
        ):
            return None, None
        state.commanded_position = target
        state.commanded_at = now
        return ShutterCommand(cover.entity_id, target), None

    # -- helpers --------------------------------------------------------------

    def _wind_offset(self, env: ShutterEnvironment) -> float:
        """Extra degrees that count as frost when strong wind is forecast."""
        p = self.params
        end = env.now + WIND_HORIZON
        speeds = [
            f.wind_speed
            for f in env.forecast
            if f.wind_speed is not None and env.now <= f.when <= end
        ]
        return p.wind_offset if speeds and max(speeds) >= p.wind_threshold else 0.0

    def _track_sun(
        self, room: ShutterRoomInput, env: ShutterEnvironment, rt: ShutterRuntime
    ) -> None:
        """Keep `sun_active` stable: a change must last for a while."""
        raw = self._sun_on_facade(room, env)
        if raw == rt.sun_active:
            rt.sun_candidate, rt.sun_since = raw, None
        elif rt.sun_candidate != raw or rt.sun_since is None:
            rt.sun_candidate, rt.sun_since = raw, env.now
        elif env.now - rt.sun_since >= SUN_STABLE:
            rt.sun_active, rt.sun_since = raw, None

    def _sun_on_facade(self, room: ShutterRoomInput, env: ShutterEnvironment) -> bool:
        p = self.params
        if env.sun_elevation is None or env.sun_elevation < p.sun_min_elevation:
            return False
        if room.facade_azimuth is not None:
            if env.sun_azimuth is None:
                return False
            diff = abs(env.sun_azimuth - room.facade_azimuth) % 360
            if min(diff, 360 - diff) > p.sun_azimuth_tolerance:
                return False
        return env.solar_ratio is None or env.solar_ratio >= p.sun_min_ratio

    @staticmethod
    def _quiet_end(rt: ShutterRuntime, sleep: SleepState, now: datetime) -> datetime | None:
        """End of the running quiet period, later if the home sleeps on."""
        base = rt.quiet_until
        if base is None:
            return None
        end = base
        if sleep.ends_at is not None and base < sleep.ends_at <= base + MAX_SLEEP_EXTENSION:
            end = sleep.ends_at
        if now < end:
            return end
        if sleep.sleeping and now < base + MAX_SLEEP_EXTENSION:
            return base + MAX_SLEEP_EXTENSION
        return None

    @staticmethod
    def _frost_expected(
        env: ShutterEnvironment, smoothed: float, threshold: float, end: datetime
    ) -> bool:
        """Whether the night gets colder than the threshold (forecast, else the current value)."""
        values = [
            f.temperature
            for f in env.forecast
            if f.temperature is not None and env.now <= f.when <= end
        ]
        return (min(values) if values else smoothed) < threshold

    # -- persistence ----------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Serialize the smoothed outdoor value."""
        return {"smoothed": self.smoother.value, "smoothed_at": _iso(self.smoother.updated_at)}

    def restore(self, data: dict[str, Any] | None) -> None:
        """Restore state saved by to_dict."""
        data = data or {}
        value, at = data.get("smoothed"), _parse(data.get("smoothed_at"))
        if isinstance(value, (int, float)) and at is not None:
            self.smoother.value, self.smoother.updated_at = float(value), at


def _closing_due(state: CoverState, night_close_at: datetime | None) -> bool:
    """A cover that did not get the evening closing yet."""
    return night_close_at is not None and (
        state.commanded_at is None or state.commanded_at < night_close_at
    )


def _forget(state: CoverState) -> None:
    state.closed_by_us = False
    state.saved_position = None
    state.commanded_position = None
    state.commanded_at = None
    state.reopening = False


def _cover_status(cover: CoverInput, rt: ShutterRuntime, reason: ShutterReason) -> CoverDecision:
    state = rt.covers.get(cover.entity_id) or CoverState()
    return CoverDecision(
        cover.entity_id, reason, cover.position, state.closed_by_us, state.saved_position
    )


def _night_end(
    now: datetime, rt: ShutterRuntime, env: ShutterEnvironment
) -> tuple[datetime | None, bool]:
    """Next morning if the night may begin now, and whether the evening time has passed."""
    in_night = _occurrence(now, rt.evening, past=True) > _occurrence(now, rt.morning, past=True)
    if in_night or _is_dusk(now, env):
        return _occurrence(now, rt.morning, past=False), in_night
    return None, False


def _is_dusk(now: datetime, env: ShutterEnvironment) -> bool:
    """Sun below the horizon in the afternoon or evening."""
    return env.sun_elevation is not None and env.sun_elevation < 0 and now.hour >= 12


def _at(now: datetime, day: date, minute: int) -> datetime:
    return datetime.combine(day, time(), tzinfo=now.tzinfo) + timedelta(minutes=minute)


def _occurrence(now: datetime, minute: int, *, past: bool) -> datetime:
    """Latest time of day at or before now, or the next one after now (local time)."""
    today = _at(now, now.date(), minute)
    if past:
        return today if today <= now else _at(now, now.date() - timedelta(days=1), minute)
    return today if today > now else _at(now, now.date() + timedelta(days=1), minute)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _parse(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _float(value: Any, default: float | None) -> Any:
    return (
        float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else default
    )


def _int(value: Any, default: int) -> int:
    return (
        int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else default
    )


def _wish(value: Any) -> ShutterWish:
    try:
        return ShutterWish(value)
    except ValueError:
        return ShutterWish.HOLD
