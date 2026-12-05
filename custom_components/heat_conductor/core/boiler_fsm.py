"""Boiler state machine: decides whether heat is released to the boiler.

The relay replaces the room thermostat contact of the boiler. It does not switch
the burner: while the release is on, the boiler follows its own controller
(heating curve, modulation, anti-cycling lock) and may fire several times. What
HeatConductor controls is when a release starts and ends:

- minimum release time, minimum pause and maximum releases per hour,
- a running burner is not cut off: the release ends after the burner cycle,
- once a burner cycle is done and the demand would not justify a new release,
  the release ends instead of letting the boiler fire again after its lock time.

In observation mode the same logic runs against a virtual boiler, so its
decisions can be compared with reality before it is allowed to switch anything.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from .demand import DemandSummary
from .models import BoilerState, ControlParams, OperatingMode, Reason

HOUR = timedelta(hours=1)
_HOLDING_REASONS = frozenset(
    {
        Reason.COLD_ROOM_HOLDS,
        Reason.DEFICIT_START,
        Reason.PERSISTENT_DEFICIT,
        Reason.DEFICIT_RELEASE_LIMIT,
    }
)


@dataclass(frozen=True, slots=True)
class BoilerInputs:
    """Everything the state machine needs for one step."""

    now: datetime
    demand: DemandSummary
    outdoor_smoothed: float | None
    flow_temperature: float | None
    mode: OperatingMode
    automation_enabled: bool
    actuator_active: bool
    relay_on: bool | None
    forecast_outdoor: float | None = None
    burner_on: bool | None = None  # the real burner (sensor or gas flow)
    # Heat network: wait this long for another room before starting (None = do not wait).
    bundle_wait: timedelta | None = None


@dataclass(frozen=True, slots=True)
class BoilerDecision:
    """Result of one step."""

    state: BoilerState
    reason: Reason
    request_heat: bool
    command_allowed: bool
    remaining: timedelta | None
    starts_last_hour: int
    release_burner_starts: int = 0
    # Rooms that hold or force the release (cold room reasons only).
    holding_rooms: tuple[str, ...] = ()


class BoilerController:
    """Short-cycle protected on/off controller with safety overrides."""

    def __init__(self, params: ControlParams) -> None:
        self.params = params
        self.is_on = False
        self.on_since: datetime | None = None
        self.off_since: datetime | None = None
        self.starts: deque[datetime] = deque()
        self.frost_active = False
        # True while the state mirrors the physical relay (not the virtual boiler).
        self.follows_relay = False
        self._started_at: datetime | None = None
        self._demand_since: datetime | None = None
        self._manual_until: datetime | None = None
        self._last_command: bool | None = None
        self._last_relay: bool | None = None
        # Burner within the current release (only while the relay is really switched).
        self.release_burner_starts = 0
        self._burner_seen = False
        self._last_burner: bool | None = None
        self._burner_firing = False
        self._finish_since: datetime | None = None
        # Starts that rest on a cold room alone wait until then.
        self._deficit_pause_until: datetime | None = None
        self._holding: tuple[str, ...] = ()

    # -- persistence -------------------------------------------------------

    def to_dict(self) -> dict[str, Any]:
        """Serialize state that must survive a restart."""
        return {
            "is_on": self.is_on,
            "on_since": _iso(self.on_since),
            "off_since": _iso(self.off_since),
            "starts": [s.isoformat() for s in self.starts],
            "follows_relay": self.follows_relay,
            "deficit_pause_until": _iso(self._deficit_pause_until),
        }

    def restore(self, data: dict[str, Any]) -> None:
        """Restore state saved by to_dict."""
        self.is_on = bool(data.get("is_on", False))
        self.on_since = _parse(data.get("on_since"))
        self.off_since = _parse(data.get("off_since"))
        self.starts = deque(s for s in map(_parse, data.get("starts", [])) if s is not None)
        self.follows_relay = bool(data.get("follows_relay", False))
        self._deficit_pause_until = _parse(data.get("deficit_pause_until"))

    # -- commands ----------------------------------------------------------

    def note_command(self, value: bool) -> None:
        """Remember what was last sent to the relay (for manual detection)."""
        self._last_command = value

    # -- main step ---------------------------------------------------------

    def step(self, inp: BoilerInputs) -> BoilerDecision:
        """Advance the state machine by one evaluation."""
        p = self.params
        now = inp.now
        if self._started_at is None:
            self._started_at = now
        while self.starts and now - self.starts[0] >= HOUR:
            self.starts.popleft()
        self._track_burner(inp)
        self._holding = inp.demand.holding_rooms

        if not inp.automation_enabled:
            self._last_relay = None
            self.follows_relay = False
            if inp.relay_on is not None and inp.relay_on != self.is_on:
                self._switch(inp.relay_on, now)
            return self._decide(BoilerState.DISABLED, Reason.AUTOMATION_DISABLED, command=False)

        if inp.actuator_active:
            if inp.relay_on is None:
                return self._decide(BoilerState.FAILSAFE, Reason.RELAY_UNAVAILABLE, command=False)
            self._track_relay(inp.relay_on, now)
            if self._manual_until is not None:
                if now < self._manual_until:
                    return self._decide(
                        BoilerState.MANUAL,
                        Reason.MANUAL_OVERRIDE,
                        command=False,
                        remaining=self._manual_until - now,
                    )
                self._manual_until = None
                self._last_command = inp.relay_on
        else:
            self._last_relay = None
            self._manual_until = None
            self.follows_relay = False

        demand = inp.demand
        if demand.total is None:
            if now - self._started_at < p.startup_grace:
                return self._decide(BoilerState.STARTING, Reason.STARTUP, command=False)
            self.frost_active = False
            return self._stop(now, BoilerState.FAILSAFE, Reason.NO_DATA, hard=True)

        if inp.flow_temperature is not None and inp.flow_temperature >= p.max_flow_temperature:
            self.frost_active = False
            return self._stop(now, BoilerState.FAILSAFE, Reason.OVERTEMPERATURE, hard=True)

        if demand.min_temperature is not None:
            if demand.min_temperature < p.frost_limit:
                self.frost_active = True
            elif demand.min_temperature >= p.frost_limit + p.frost_release_hysteresis:
                self.frost_active = False
        if self.frost_active:
            if self.is_on:
                return self._decide(BoilerState.FROST_PROTECTION, Reason.FROST_PROTECTION)
            return self._start(now, BoilerState.FROST_PROTECTION, Reason.FROST_PROTECTION)

        if inp.mode is OperatingMode.OFF:
            return self._stop(now, BoilerState.OFF, Reason.MODE_OFF, hard=True)
        if inp.mode is OperatingMode.FROST_PROTECTION:
            return self._stop(now, BoilerState.OFF, Reason.FROST_ONLY)
        if (
            inp.mode is not OperatingMode.COMFORT
            and inp.outdoor_smoothed is not None
            and inp.outdoor_smoothed >= p.heating_limit
            and not (
                p.use_forecast
                and inp.forecast_outdoor is not None
                and inp.forecast_outdoor < p.heating_limit - 1.0
            )
        ):
            return self._stop(now, BoilerState.SUMMER, Reason.SUMMER_MODE)

        total = demand.total
        deficit_start = (demand.max_deficit or 0.0) >= p.immediate_start_deficit
        # A room that stays cold for long counts like a large deficit: its share of the
        # mean demand is too small to start (or keep) a release on its own.
        immediate = deficit_start or demand.persistent_deficit

        if self.is_on:
            self._demand_since = None
            if (
                p.max_burner_starts_per_release > 0
                and inp.actuator_active
                and inp.burner_on is False
                and self.release_burner_starts >= p.max_burner_starts_per_release
            ):
                # The boiler keeps firing for a small demand: end the release, whatever
                # holds it (a cold room or a demand above the start threshold).
                return self._end_with_pause(now, Reason.BURNER_SHORT_CYCLING)
            if (
                p.residual_heat_stop
                and demand.max_deficit is not None
                and demand.max_deficit <= -p.residual_heat_margin
                and total < p.start_threshold
            ):
                # Every room is above its target: let the stored heat do the rest.
                return self._stop(now, BoilerState.OFF, Reason.RESIDUAL_HEAT)
            demand_over = total <= p.stop_threshold
            cycle_done = (
                p.end_after_burner_cycle
                and self._burner_seen
                and inp.actuator_active
                and inp.burner_on is False
                and total < p.start_threshold
            )
            if not immediate:
                if demand_over:
                    return self._stop(now, BoilerState.OFF, Reason.DEMAND_SATISFIED)
                if cycle_done:
                    # The boiler finished a burner cycle and would fire again after its
                    # lock time for a demand that would not start a new release.
                    return self._stop(now, BoilerState.OFF, Reason.BURNER_CYCLE_DONE)
            elif (
                p.max_deficit_release > timedelta(0)
                and total < p.start_threshold
                and self.on_since is not None
                and now - self.on_since >= p.max_deficit_release
            ):
                return self._end_with_pause(now, Reason.DEFICIT_RELEASE_LIMIT)
            self._finish_since = None
            if immediate and (demand_over or cycle_done):
                return self._decide(BoilerState.HEATING, Reason.COLD_ROOM_HOLDS)
            return self._decide(BoilerState.HEATING, Reason.DEMAND_CONTINUES)

        if total < p.start_threshold:
            self._demand_since = None
            if not immediate:
                return self._decide(BoilerState.OFF, Reason.NO_DEMAND)
            if self._deficit_pause_until is not None and now < self._deficit_pause_until:
                return self._decide(
                    BoilerState.OFF,
                    Reason.WAITING_DEFICIT_PAUSE,
                    remaining=self._deficit_pause_until - now,
                )
        elif self._demand_since is None:
            self._demand_since = now

        if not immediate:
            waited = now - self._demand_since if self._demand_since else timedelta(0)
            if waited < p.start_confirm:
                return self._decide(
                    BoilerState.OFF,
                    Reason.WAITING_CONFIRMATION,
                    remaining=p.start_confirm - waited,
                )
            if inp.bundle_wait is not None and waited < inp.bundle_wait:
                # Too few radiators for a sensible burner run, another room joins soon.
                return self._decide(
                    BoilerState.OFF, Reason.BUNDLING, remaining=inp.bundle_wait - waited
                )
        if deficit_start:
            reason = Reason.DEFICIT_START
        elif immediate:
            reason = Reason.PERSISTENT_DEFICIT
        else:
            reason = Reason.DEMAND_START
        return self._start(now, BoilerState.HEATING, reason)

    # -- helpers -----------------------------------------------------------

    def _track_burner(self, inp: BoilerInputs) -> None:
        """Count burner starts within the current release."""
        switching = inp.actuator_active and self.is_on
        self._burner_firing = switching and inp.burner_on is True
        if not switching:
            self._last_burner = None
            return
        if inp.burner_on is True and self._last_burner is not True:
            self.release_burner_starts += 1
            self._burner_seen = True
        if inp.burner_on is not None:
            self._last_burner = inp.burner_on

    def _track_relay(self, relay_on: bool, now: datetime) -> None:
        """Follow the physical relay and detect switching we did not command."""
        previous = self._last_relay
        self._last_relay = relay_on
        if previous is None:
            self._last_command = relay_on
            if self.follows_relay and relay_on == self.is_on:
                # Restart while in control: the persisted timers are still valid.
                return
            # Taking over (e.g. leaving observation mode): adopt the physical state.
            # How long the relay has been off is unknown, so no pause is enforced.
            self.follows_relay = True
            if relay_on and not self.is_on:
                self.on_since = now
            if not relay_on:
                self.off_since = None
            self.is_on = relay_on
            return
        if relay_on == previous:
            # A relay lagging behind a command is retried by the coordinator.
            return
        if relay_on != self._last_command:
            self._manual_until = now + self.params.manual_override
        if relay_on != self.is_on:
            self._switch(relay_on, now)

    def _start(self, now: datetime, state: BoilerState, reason: Reason) -> BoilerDecision:
        p = self.params
        if self.off_since is not None and now - self.off_since < p.min_pause:
            return self._decide(
                BoilerState.OFF,
                Reason.WAITING_MIN_PAUSE,
                remaining=p.min_pause - (now - self.off_since),
            )
        if len(self.starts) >= p.max_starts_per_hour:
            return self._decide(
                BoilerState.OFF,
                Reason.WAITING_MAX_STARTS,
                remaining=self.starts[0] + HOUR - now,
            )
        self._switch(True, now)
        return self._decide(state, reason)

    def _stop(
        self, now: datetime, state: BoilerState, reason: Reason, *, hard: bool = False
    ) -> BoilerDecision:
        p = self.params
        if self.is_on and not hard and self.on_since is not None:
            ran = now - self.on_since
            if ran < p.min_run:
                return self._decide(
                    BoilerState.HEATING, Reason.MIN_RUNTIME, remaining=p.min_run - ran
                )
        if self.is_on and not hard and p.finish_burner_cycle and self._burner_firing:
            # Cutting a running burner wastes its start: let the cycle end first.
            if self._finish_since is None:
                self._finish_since = now
            waited = now - self._finish_since
            if waited < p.finish_timeout:
                return self._decide(
                    BoilerState.HEATING,
                    Reason.BURNER_FINISHING,
                    remaining=p.finish_timeout - waited,
                )
        if self.is_on:
            self._switch(False, now)
        return self._decide(state, reason)

    def _end_with_pause(self, now: datetime, reason: Reason) -> BoilerDecision:
        """End a release for a cold room's sake and block restarts that rest on it alone."""
        decision = self._stop(now, BoilerState.OFF, reason)
        if not self.is_on and self.params.deficit_release_pause > timedelta(0):
            self._deficit_pause_until = now + self.params.deficit_release_pause
        return decision

    def _switch(self, on: bool, now: datetime) -> None:
        if on == self.is_on:
            return
        self.is_on = on
        self.release_burner_starts = 0
        self._burner_seen = False
        self._last_burner = None
        self._finish_since = None
        if on:
            self.on_since = now
            self.starts.append(now)
            self._demand_since = None
        else:
            self.off_since = now

    def _decide(
        self,
        state: BoilerState,
        reason: Reason,
        *,
        command: bool = True,
        remaining: timedelta | None = None,
    ) -> BoilerDecision:
        return BoilerDecision(
            state=state,
            reason=reason,
            request_heat=self.is_on,
            command_allowed=command,
            remaining=remaining,
            starts_last_hour=len(self.starts),
            release_burner_starts=self.release_burner_starts,
            holding_rooms=self._holding if reason in _HOLDING_REASONS else (),
        )


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _parse(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None
