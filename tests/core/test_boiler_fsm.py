"""Tests for the boiler state machine."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta, timezone

from custom_components.heat_conductor.core.boiler_fsm import BoilerController, BoilerInputs
from custom_components.heat_conductor.core.demand import DemandSummary
from custom_components.heat_conductor.core.models import (
    BoilerState,
    ControlParams,
    OperatingMode,
    Reason,
)

from .helpers import T0, demand

PARAMS = ControlParams()


def inputs(
    now: datetime,
    summary: DemandSummary,
    *,
    mode: OperatingMode = OperatingMode.AUTO,
    outdoor: float | None = 5.0,
    flow: float | None = None,
    automation: bool = True,
    actuator: bool = False,
    relay: bool | None = None,
) -> BoilerInputs:
    return BoilerInputs(
        now=now,
        demand=summary,
        outdoor_smoothed=outdoor,
        flow_temperature=flow,
        mode=mode,
        automation_enabled=automation,
        actuator_active=actuator,
        relay_on=relay,
    )


def minutes(m: float) -> datetime:
    return T0 + timedelta(minutes=m)


def test_start_requires_confirmation() -> None:
    fsm = BoilerController(PARAMS)
    first = fsm.step(inputs(minutes(0), demand(0.5)))
    assert first.reason is Reason.WAITING_CONFIRMATION
    assert not first.request_heat
    started = fsm.step(inputs(minutes(5), demand(0.5)))
    assert started.state is BoilerState.HEATING
    assert started.reason is Reason.DEMAND_START
    assert started.request_heat


def test_confirmation_resets_when_demand_drops() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(0.5)))
    assert fsm.step(inputs(minutes(3), demand(0.1))).reason is Reason.NO_DEMAND
    assert fsm.step(inputs(minutes(6), demand(0.5))).reason is Reason.WAITING_CONFIRMATION


def test_large_deficit_starts_immediately() -> None:
    fsm = BoilerController(PARAMS)
    decision = fsm.step(inputs(minutes(0), demand(0.1, max_deficit=1.5)))
    assert decision.reason is Reason.DEFICIT_START
    assert decision.request_heat


def test_min_runtime_and_min_pause() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(0.2, max_deficit=1.2)))
    held = fsm.step(inputs(minutes(10), demand(0.0)))
    assert held.reason is Reason.MIN_RUNTIME
    assert held.request_heat
    assert held.remaining == timedelta(minutes=10)

    stopped = fsm.step(inputs(minutes(20), demand(0.0)))
    assert stopped.reason is Reason.DEMAND_SATISFIED
    assert not stopped.request_heat

    waiting = fsm.step(inputs(minutes(25), demand(0.9, max_deficit=2.0)))
    assert waiting.reason is Reason.WAITING_MIN_PAUSE
    assert waiting.remaining == timedelta(minutes=10)
    assert fsm.step(inputs(minutes(35), demand(0.9, max_deficit=2.0))).request_heat


def test_max_starts_per_hour() -> None:
    params = ControlParams(min_run=timedelta(minutes=1), min_pause=timedelta(minutes=1))
    fsm = BoilerController(params)
    t = 0.0
    for _ in range(3):
        assert fsm.step(inputs(minutes(t), demand(1.0, max_deficit=2.0))).request_heat
        t += 2
        assert not fsm.step(inputs(minutes(t), demand(0.0))).request_heat
        t += 2
    blocked = fsm.step(inputs(minutes(t), demand(1.0, max_deficit=2.0)))
    assert blocked.reason is Reason.WAITING_MAX_STARTS
    assert fsm.step(inputs(minutes(61), demand(1.0, max_deficit=2.0))).request_heat


def test_no_data_after_startup_grace_is_failsafe() -> None:
    fsm = BoilerController(PARAMS)
    assert fsm.step(inputs(minutes(0), demand(None))).state is BoilerState.STARTING
    decision = fsm.step(inputs(minutes(3), demand(None)))
    assert decision.state is BoilerState.FAILSAFE
    assert decision.reason is Reason.NO_DATA


def test_failsafe_stops_immediately_ignoring_min_run() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(1.0, max_deficit=2.0)))
    decision = fsm.step(inputs(minutes(5), demand(None)))
    assert decision.state is BoilerState.FAILSAFE
    assert not decision.request_heat


def test_overtemperature_stops() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(1.0, max_deficit=2.0)))
    decision = fsm.step(inputs(minutes(1), demand(1.0, max_deficit=2.0), flow=85.0))
    assert decision.reason is Reason.OVERTEMPERATURE
    assert not decision.request_heat


def test_summer_mode_blocks_but_comfort_overrides() -> None:
    fsm = BoilerController(PARAMS)
    assert (
        fsm.step(inputs(minutes(0), demand(1.0, max_deficit=2.0), outdoor=18.0)).state
        is BoilerState.SUMMER
    )
    comfort = fsm.step(
        inputs(minutes(1), demand(1.0, max_deficit=2.0), outdoor=18.0, mode=OperatingMode.COMFORT)
    )
    assert comfort.request_heat


def test_frost_protection_even_when_mode_off() -> None:
    fsm = BoilerController(PARAMS)
    decision = fsm.step(
        inputs(minutes(0), demand(0.0, min_temperature=5.0), mode=OperatingMode.OFF)
    )
    assert decision.state is BoilerState.FROST_PROTECTION
    assert decision.request_heat
    still = fsm.step(inputs(minutes(30), demand(0.0, min_temperature=6.5), mode=OperatingMode.OFF))
    assert still.state is BoilerState.FROST_PROTECTION
    released = fsm.step(
        inputs(minutes(40), demand(0.0, min_temperature=7.2), mode=OperatingMode.OFF)
    )
    assert released.reason is Reason.MODE_OFF
    assert not released.request_heat


def test_mode_off_stops_immediately() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(1.0, max_deficit=2.0)))
    decision = fsm.step(inputs(minutes(1), demand(1.0, max_deficit=2.0), mode=OperatingMode.OFF))
    assert not decision.request_heat


def test_relay_unavailable_is_failsafe_without_command() -> None:
    fsm = BoilerController(PARAMS)
    decision = fsm.step(inputs(minutes(0), demand(1.0), actuator=True, relay=None))
    assert decision.reason is Reason.RELAY_UNAVAILABLE
    assert not decision.command_allowed


def test_manual_switching_is_detected_and_respected() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(0.0), actuator=True, relay=False))
    fsm.note_command(False)
    decision = fsm.step(inputs(minutes(1), demand(0.0), actuator=True, relay=True))
    assert decision.state is BoilerState.MANUAL
    assert decision.request_heat
    assert not decision.command_allowed
    resumed = fsm.step(inputs(minutes(62), demand(0.0), actuator=True, relay=True))
    assert resumed.reason is Reason.DEMAND_SATISFIED
    assert not resumed.request_heat


def test_commanded_switching_is_not_manual() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(0.0), actuator=True, relay=False))
    decision = fsm.step(
        inputs(minutes(1), demand(1.0, max_deficit=2.0), actuator=True, relay=False)
    )
    assert decision.request_heat
    fsm.note_command(True)
    following = fsm.step(
        inputs(minutes(2), demand(1.0, max_deficit=2.0), actuator=True, relay=True)
    )
    assert following.state is BoilerState.HEATING


def test_residual_heat_stops_when_all_rooms_above_target() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(1.0, max_deficit=2.0)))
    held = fsm.step(inputs(minutes(10), demand(0.2, max_deficit=-0.5)))
    assert held.reason is Reason.MIN_RUNTIME
    stopped = fsm.step(inputs(minutes(21), demand(0.2, max_deficit=-0.5)))
    assert stopped.reason is Reason.RESIDUAL_HEAT
    assert not stopped.request_heat


def test_forecast_of_cold_weather_overrides_summer_mode() -> None:
    fsm = BoilerController(PARAMS)
    summer = BoilerInputs(
        now=minutes(0),
        demand=demand(1.0, max_deficit=2.0),
        outdoor_smoothed=17.0,
        flow_temperature=None,
        mode=OperatingMode.AUTO,
        automation_enabled=True,
        actuator_active=False,
        relay_on=None,
        forecast_outdoor=17.0,
    )
    assert fsm.step(summer).state is BoilerState.SUMMER
    cold = BoilerInputs(
        now=minutes(1),
        demand=demand(1.0, max_deficit=2.0),
        outdoor_smoothed=17.0,
        flow_temperature=None,
        mode=OperatingMode.AUTO,
        automation_enabled=True,
        actuator_active=False,
        relay_on=None,
        forecast_outdoor=8.0,
    )
    assert fsm.step(cold).request_heat


def test_leaving_observation_adopts_relay_without_pause() -> None:
    fsm = BoilerController(PARAMS)
    assert fsm.step(inputs(minutes(0), demand(1.0, max_deficit=2.0))).request_heat
    fsm.step(inputs(minutes(30), demand(0.0)))
    decision = fsm.step(
        inputs(minutes(31), demand(1.0, max_deficit=2.0), actuator=True, relay=False)
    )
    assert decision.reason is Reason.DEFICIT_START
    assert decision.request_heat


def test_lagging_relay_does_not_reset_state() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(0.0), actuator=True, relay=False))
    assert fsm.step(
        inputs(minutes(1), demand(1.0, max_deficit=2.0), actuator=True, relay=False)
    ).request_heat
    fsm.note_command(True)
    still = fsm.step(inputs(minutes(2), demand(1.0, max_deficit=2.0), actuator=True, relay=False))
    assert still.request_heat
    assert still.state is BoilerState.HEATING


def test_restart_while_in_control_keeps_min_pause() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(0.0), actuator=True, relay=False))
    fsm.step(inputs(minutes(1), demand(1.0, max_deficit=2.0), actuator=True, relay=False))
    fsm.note_command(True)
    fsm.step(inputs(minutes(2), demand(1.0, max_deficit=2.0), actuator=True, relay=True))
    fsm.step(inputs(minutes(25), demand(0.0), actuator=True, relay=True))
    fsm.note_command(False)
    fsm.step(inputs(minutes(26), demand(0.0), actuator=True, relay=False))

    restarted = BoilerController(PARAMS)
    restarted.restore(fsm.to_dict())
    decision = restarted.step(
        inputs(minutes(30), demand(1.0, max_deficit=2.0), actuator=True, relay=False)
    )
    assert decision.reason is Reason.WAITING_MIN_PAUSE


def test_automation_disabled_never_commands() -> None:
    fsm = BoilerController(PARAMS)
    decision = fsm.step(
        inputs(minutes(0), demand(1.0, max_deficit=2.0), automation=False, relay=True)
    )
    assert decision.state is BoilerState.DISABLED
    assert not decision.command_allowed


def test_state_roundtrip() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(1.0, max_deficit=2.0)))
    restored = BoilerController(PARAMS)
    restored.restore(fsm.to_dict())
    assert restored.is_on
    assert restored.on_since == minutes(0)
    assert len(restored.starts) == 1


def test_persistent_deficit_starts_below_start_threshold() -> None:
    fsm = BoilerController(PARAMS)
    decision = fsm.step(inputs(minutes(0), demand(0.17, max_deficit=0.9, persistent_deficit=True)))
    assert decision.reason is Reason.PERSISTENT_DEFICIT
    assert decision.request_heat


def test_classic_deficit_keeps_its_reason_with_persistent_flag() -> None:
    fsm = BoilerController(PARAMS)
    decision = fsm.step(inputs(minutes(0), demand(0.17, max_deficit=1.5, persistent_deficit=True)))
    assert decision.reason is Reason.DEFICIT_START


def test_persistent_deficit_keeps_the_release_running() -> None:
    fsm = BoilerController(PARAMS)
    starving = demand(0.05, max_deficit=0.9, persistent_deficit=True)
    assert fsm.step(inputs(minutes(0), starving)).request_heat
    # Neither the stop threshold nor a finished burner cycle ends it while a room starves.
    assert fsm.step(inputs(minutes(30), starving)).request_heat
    ended = fsm.step(inputs(minutes(40), demand(0.05, max_deficit=0.3)))
    assert ended.reason is Reason.DEMAND_SATISFIED


def test_persistent_deficit_ignores_burner_cycle_end() -> None:
    def step(m: float, starving: DemandSummary, relay: bool, burner: bool):
        base = inputs(minutes(m), starving, actuator=True, relay=relay)
        return fsm.step(replace(base, burner_on=burner))

    fsm = BoilerController(PARAMS)
    starving = demand(0.17, max_deficit=0.9, persistent_deficit=True)
    assert step(0, starving, False, False).request_heat
    fsm.note_command(True)
    step(1, starving, True, True)
    # The burner cycle is over and the demand is below the start threshold.
    held = step(30, starving, True, False)
    assert held.reason is Reason.COLD_ROOM_HOLDS
    done = step(31, demand(0.17, max_deficit=0.3), True, False)
    assert done.reason is Reason.BURNER_CYCLE_DONE


def test_persistent_deficit_respects_min_pause() -> None:
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(minutes(0), demand(0.2, max_deficit=1.2)))
    assert not fsm.step(inputs(minutes(20), demand(0.0))).request_heat
    starving = demand(0.17, max_deficit=0.9, persistent_deficit=True)
    waiting = fsm.step(inputs(minutes(25), starving))
    assert waiting.reason is Reason.WAITING_MIN_PAUSE
    assert not waiting.request_heat
    assert fsm.step(inputs(minutes(35), starving)).reason is Reason.PERSISTENT_DEFICIT


def test_min_runtime_counts_real_time_across_a_clock_change() -> None:
    """Fixed-offset local times (as the HA layer hands them in) stay exact."""
    cest = timezone(timedelta(hours=2))
    cet = timezone(timedelta(hours=1))
    fsm = BoilerController(PARAMS)
    fsm.step(inputs(datetime(2026, 10, 25, 2, 40, tzinfo=cest), demand(0.2, max_deficit=1.2)))
    # 02:50 CEST, 10 real minutes in: held for the 10 that remain.
    held = fsm.step(inputs(datetime(2026, 10, 25, 2, 50, tzinfo=cest), demand(0.0)))
    assert held.reason is Reason.MIN_RUNTIME
    assert held.remaining == timedelta(minutes=10)
    # 02:00 CET is 20 real minutes in (02:40 CEST = 00:40 UTC).
    stopped = fsm.step(inputs(datetime(2026, 10, 25, 2, 0, tzinfo=cet), demand(0.0)))
    assert stopped.reason is Reason.DEMAND_SATISFIED
    assert not stopped.request_heat


# -- short-cycle guard and limits for a release held by a cold room -------------

COLD = demand(0.2, max_deficit=3.0, holding_rooms=("Küche",))


def _drive(fsm: BoilerController, m: float, summary: DemandSummary, burner: bool | None):
    """One step with the actuator active; the relay follows the controller."""
    base = inputs(minutes(m), summary, actuator=True, relay=fsm.is_on)
    decision = fsm.step(replace(base, burner_on=burner))
    fsm.note_command(decision.request_heat)
    return decision


def test_short_cycling_ends_a_release_held_by_a_cold_room() -> None:
    fsm = BoilerController(PARAMS)
    assert _drive(fsm, 0, COLD, False).reason is Reason.DEFICIT_START
    ended = None
    for cycle in range(4):
        start = 1 + cycle * 14
        for minute in range(start, start + 4):
            assert _drive(fsm, minute, COLD, True).request_heat
        decision = _drive(fsm, start + 4, COLD, False)
        if not decision.request_heat:
            ended = decision
            break
        assert fsm.release_burner_starts == cycle + 1
        assert decision.reason is not Reason.BURNER_SHORT_CYCLING
        for minute in range(start + 5, start + 14):
            _drive(fsm, minute, COLD, False)
    # Burner start 3 is over and the burner is off: the release ends there.
    assert ended is not None
    assert ended.reason is Reason.BURNER_SHORT_CYCLING
    assert fsm.release_burner_starts == 0  # reset by the stop
    assert fsm.is_on is False


def test_short_cycling_applies_above_the_start_threshold_too() -> None:
    fsm = BoilerController(PARAMS)
    high = demand(0.5, max_deficit=0.0)
    _drive(fsm, 0, high, False)
    _drive(fsm, 5, high, False)
    assert fsm.is_on
    for k in range(3):
        _drive(fsm, 25 + k * 10, high, True)
        decision = _drive(fsm, 28 + k * 10, high, False)
    assert decision.reason is Reason.BURNER_SHORT_CYCLING


def test_short_cycling_waits_for_min_run() -> None:
    fsm = BoilerController(replace(PARAMS, min_run=timedelta(minutes=60)))
    _drive(fsm, 0, COLD, False)
    for k in range(3):
        _drive(fsm, 1 + k * 3, COLD, True)
        decision = _drive(fsm, 2 + k * 3, COLD, False)
    assert decision.reason is Reason.MIN_RUNTIME
    assert decision.request_heat


def test_deficit_release_limit_and_pause_without_burner_sensor() -> None:
    fsm = BoilerController(PARAMS)
    assert _drive(fsm, 0, COLD, None).reason is Reason.DEFICIT_START
    assert _drive(fsm, 89, COLD, None).reason is Reason.DEMAND_CONTINUES
    ended = _drive(fsm, 90, COLD, None)
    assert ended.reason is Reason.DEFICIT_RELEASE_LIMIT
    assert ended.holding_rooms == ("Küche",)
    assert not ended.request_heat
    # min_pause (15 min) is over, the cold-room pause (45 min) is not.
    waiting = _drive(fsm, 110, COLD, None)
    assert waiting.state is BoilerState.OFF
    assert waiting.reason is Reason.WAITING_DEFICIT_PAUSE
    assert waiting.remaining == timedelta(minutes=25)
    assert _drive(fsm, 134, COLD, None).reason is Reason.WAITING_DEFICIT_PAUSE
    assert _drive(fsm, 135, COLD, None).reason is Reason.DEFICIT_START


def test_deficit_pause_does_not_block_a_normal_demand_start() -> None:
    fsm = BoilerController(PARAMS)
    _drive(fsm, 0, COLD, None)
    assert _drive(fsm, 90, COLD, None).reason is Reason.DEFICIT_RELEASE_LIMIT
    high = demand(0.5, max_deficit=0.2)
    assert _drive(fsm, 91, high, None).reason is Reason.WAITING_CONFIRMATION
    assert _drive(fsm, 96, high, None).reason is Reason.WAITING_MIN_PAUSE
    started = _drive(fsm, 105, high, None)
    assert started.reason is Reason.DEMAND_START
    assert started.request_heat


def test_limit_does_not_end_a_release_with_enough_demand() -> None:
    fsm = BoilerController(PARAMS)
    high = demand(0.4, max_deficit=3.0)
    _drive(fsm, 0, high, None)
    assert _drive(fsm, 200, high, None).reason is Reason.DEMAND_CONTINUES


def test_cold_room_holds_names_the_room() -> None:
    fsm = BoilerController(PARAMS)
    _drive(fsm, 0, demand(0.05, max_deficit=3.0, holding_rooms=("Küche",)), None)
    held = _drive(fsm, 30, demand(0.05, max_deficit=3.0, holding_rooms=("Küche",)), None)
    assert held.reason is Reason.COLD_ROOM_HOLDS
    assert held.holding_rooms == ("Küche",)
    assert held.request_heat
    # A plain continuing release carries no rooms.
    other = BoilerController(PARAMS)
    _drive(other, 0, demand(0.5, max_deficit=0.0), None)
    _drive(other, 5, demand(0.5, max_deficit=0.0), None)
    assert _drive(other, 30, demand(0.5), None).holding_rooms == ()


def test_zero_disables_the_new_protections() -> None:
    params = replace(
        PARAMS,
        max_burner_starts_per_release=0,
        max_deficit_release=timedelta(0),
    )
    fsm = BoilerController(params)
    _drive(fsm, 0, COLD, False)
    for k in range(6):
        _drive(fsm, 1 + k * 14, COLD, True)
        decision = _drive(fsm, 5 + k * 14, COLD, False)
        assert decision.request_heat
    assert _drive(fsm, 600, COLD, None).request_heat


def test_zero_pause_allows_an_immediate_restart() -> None:
    fsm = BoilerController(replace(PARAMS, deficit_release_pause=timedelta(0)))
    _drive(fsm, 0, COLD, None)
    assert _drive(fsm, 90, COLD, None).reason is Reason.DEFICIT_RELEASE_LIMIT
    assert _drive(fsm, 105, COLD, None).reason is Reason.DEFICIT_START


def test_deficit_pause_survives_a_restart_and_old_dicts_load() -> None:
    fsm = BoilerController(PARAMS)
    _drive(fsm, 0, COLD, None)
    _drive(fsm, 90, COLD, None)
    data = fsm.to_dict()
    assert data["deficit_pause_until"] is not None
    restored = BoilerController(PARAMS)
    restored.restore(data)
    assert _drive(restored, 110, COLD, None).reason is Reason.WAITING_DEFICIT_PAUSE
    old = {k: v for k, v in data.items() if k != "deficit_pause_until"}
    legacy = BoilerController(PARAMS)
    legacy.restore(old)
    assert _drive(legacy, 110, COLD, None).reason is Reason.DEFICIT_START
