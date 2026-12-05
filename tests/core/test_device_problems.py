"""Rooms with broken devices: no cold-room start, but still part of the mean."""

from __future__ import annotations

from datetime import datetime, timedelta

from custom_components.heat_conductor.core.demand import (
    PROBLEM_BATTERY_LOW,
    PROBLEM_DEVICE_UNAVAILABLE,
    PROBLEM_NOT_RESPONDING,
    RoomDemand,
    RoomInput,
    evaluate_room,
    summarize,
)
from custom_components.heat_conductor.core.engine import EngineSnapshot, HeatingEngine
from custom_components.heat_conductor.core.models import (
    MISSING,
    ControlParams,
    OperatingMode,
    Reading,
    Reason,
)
from custom_components.heat_conductor.core.response import ResponseTracker

from .helpers import T0, fresh, old, room

PARAMS = ControlParams()


def _kitchen(valve: Reading, deficit: float = 3.0, **kwargs: object) -> RoomInput:
    return room(
        "Kueche",
        thermostat_temperatures=(fresh(21.0 - deficit),),
        targets=(fresh(21.0),),
        valves=(valve,),
        **kwargs,  # type: ignore[arg-type]
    )


# -- evaluate_room / summarize -------------------------------------------------


def test_missing_valve_is_a_device_problem() -> None:
    result = evaluate_room(_kitchen(MISSING), T0, PARAMS)
    assert result.problems == (PROBLEM_DEVICE_UNAVAILABLE,)
    assert result.excluded
    assert result.demand == 1.0  # still computed from the deficit


def test_stale_valve_is_a_device_problem() -> None:
    result = evaluate_room(_kitchen(old(1.0)), T0, PARAMS)
    assert PROBLEM_DEVICE_UNAVAILABLE in result.problems


def test_healthy_room_has_no_problems() -> None:
    result = evaluate_room(_kitchen(fresh(1.0)), T0, PARAMS)
    assert result.problems == ()
    assert not result.excluded


def test_unavailable_entities_from_the_inputs_are_a_problem() -> None:
    result = evaluate_room(
        _kitchen(fresh(1.0), devices_unavailable=("climate.kueche",)), T0, PARAMS
    )
    assert result.problems == (PROBLEM_DEVICE_UNAVAILABLE,)


def test_battery_low_alone_does_not_exclude() -> None:
    result = evaluate_room(_kitchen(fresh(1.0), battery_low=("binary_sensor.b",)), T0, PARAMS)
    assert result.problems == (PROBLEM_BATTERY_LOW,)
    assert not result.excluded
    assert summarize((result,)).max_deficit == 3.0


def test_excluded_room_stays_in_the_mean_but_not_in_max_deficit() -> None:
    broken = evaluate_room(_kitchen(MISSING), T0, PARAMS)
    warm = evaluate_room(
        room(
            "Bad",
            thermostat_temperatures=(fresh(21.0),),
            targets=(fresh(21.0),),
            valves=(fresh(0.0),),
        ),
        T0,
        PARAMS,
    )
    summary = summarize((broken, warm))
    assert summary.total == 0.5
    assert summary.max_deficit == 0.0
    assert summarize((broken,)).max_deficit is None


# -- engine: the incident -------------------------------------------------------


def _snapshot(now: datetime, kitchen: RoomInput, *, warm: int = 5) -> EngineSnapshot:
    rooms = [kitchen] + [
        room(
            f"Warm{i}",
            thermostat_temperatures=(fresh(21.0, now),),
            targets=(fresh(21.0, now),),
            valves=(fresh(0.0, now),),
        )
        for i in range(warm)
    ]
    return EngineSnapshot(
        now=now,
        rooms=tuple(rooms),
        outdoor_sensors=(fresh(3.0, now),),
        weather_temperature=None,
        flow_temperature=None,
        return_temperature=None,
        gas_flow=None,
        gas_meter=None,
        burner_on=None,
        relay_on=None,
        mode=OperatingMode.AUTO,
        automation_enabled=True,
        actuator_active=False,
    )


def _kitchen_at(now: datetime, valve: Reading, deficit: float, **kwargs: object) -> RoomInput:
    return room(
        "Kueche",
        thermostat_temperatures=(fresh(21.0 - deficit, now),),
        targets=(fresh(21.0, now),),
        valves=(valve,),
        **kwargs,  # type: ignore[arg-type]
    )


def test_incident_valve_missing_does_not_start_or_hold_the_boiler() -> None:
    engine = HeatingEngine(ControlParams())
    for minute in range(240):
        now = T0 + timedelta(minutes=minute)
        result = engine.evaluate(_snapshot(now, _kitchen_at(now, MISSING, 3.5)))
        assert not result.decision.request_heat
        assert result.decision.reason is Reason.NO_DEMAND
        assert result.decision.holding_rooms == ()
        assert result.demand.max_deficit == 0.0
        assert not result.demand.persistent_deficit
    assert 0.1 < (result.demand.total or 0) < 0.25
    assert PROBLEM_DEVICE_UNAVAILABLE in result.room("kueche").problems


def test_same_room_with_a_working_valve_starts_the_boiler() -> None:
    engine = HeatingEngine(ControlParams())
    result = engine.evaluate(_snapshot(T0, _kitchen_at(T0, fresh(1.0), 3.5)))
    assert result.decision.request_heat
    assert result.decision.holding_rooms == ("Kueche",)


def test_battery_low_alone_still_starts_the_boiler() -> None:
    engine = HeatingEngine(ControlParams())
    kitchen = _kitchen_at(T0, fresh(1.0), 3.5, battery_low=("binary_sensor.k_battery",))
    result = engine.evaluate(_snapshot(T0, kitchen))
    assert result.decision.request_heat
    assert result.room("kueche").problems == (PROBLEM_BATTERY_LOW,)


def test_not_responding_room_is_flagged_and_stops_triggering() -> None:
    params = ControlParams(max_deficit_release=timedelta(0))
    engine = HeatingEngine(params)
    flagged_at = None
    for minute in range(200):
        now = T0 + timedelta(minutes=minute)
        result = engine.evaluate(_snapshot(now, _kitchen_at(now, fresh(1.0), 3.0), warm=15))
        if flagged_at is None and PROBLEM_NOT_RESPONDING in result.room("kueche").problems:
            flagged_at = minute
    assert flagged_at is not None
    assert 120 <= flagged_at <= 125
    assert not result.decision.request_heat
    assert result.decision.holding_rooms == ()
    assert result.demand.max_deficit == 0.0

    # The room warms up: the flag is cleared again.
    now = T0 + timedelta(minutes=201)
    result = engine.evaluate(_snapshot(now, _kitchen_at(now, fresh(1.0), 2.6), warm=15))
    assert PROBLEM_NOT_RESPONDING not in result.room("kueche").problems


def test_slowly_warming_room_is_never_flagged() -> None:
    engine = HeatingEngine(ControlParams(max_deficit_release=timedelta(0)))
    for minute in range(300):
        now = T0 + timedelta(minutes=minute)
        deficit = 3.0 - 0.01 * minute
        result = engine.evaluate(_snapshot(now, _kitchen_at(now, fresh(1.0), deficit)))
        assert PROBLEM_NOT_RESPONDING not in result.room("kueche").problems


# -- response tracker -------------------------------------------------------------


def _demand(
    now: datetime, temperature: float, **kwargs: object
) -> tuple[tuple[RoomDemand, ...], dict[str, RoomInput]]:
    inp = room(
        "Kueche",
        thermostat_temperatures=(fresh(temperature, now),),
        targets=(fresh(21.0, now),),
        valves=(fresh(1.0, now),),
        **kwargs,  # type: ignore[arg-type]
    )
    return (evaluate_room(inp, now, PARAMS),), {inp.room_id: inp}


def _run(
    tracker: ResponseTracker,
    start: datetime,
    minutes: int,
    temperature: float,
    *,
    release: bool = True,
    params: ControlParams = PARAMS,
    **kwargs: object,
) -> tuple[frozenset[str], datetime]:
    flagged: frozenset[str] = frozenset()
    now = start
    for _ in range(minutes // 5):
        now += timedelta(minutes=5)
        rooms, by_id = _demand(now, temperature, **kwargs)
        flagged = tracker.update(now, rooms, by_id, release, params)
    return flagged, now


def test_tracker_flags_after_the_release_time() -> None:
    tracker = ResponseTracker()
    tracker.update(T0, *_demand(T0, 18.0), True, PARAMS)
    flagged, now = _run(tracker, T0, 115, 18.0)
    assert flagged == frozenset()
    flagged, _ = _run(tracker, now, 10, 18.0)
    assert flagged == {"kueche"}


def test_tracker_ignores_time_without_release() -> None:
    tracker = ResponseTracker()
    tracker.update(T0, *_demand(T0, 18.0), False, PARAMS)
    flagged, now = _run(tracker, T0, 300, 18.0, release=False)
    assert flagged == frozenset()
    flagged, now = _run(tracker, now, 100, 18.0)
    assert flagged == frozenset()
    flagged, _ = _run(tracker, now, 30, 18.0)
    assert flagged == {"kueche"}


def test_tracker_resets_when_the_room_warms() -> None:
    tracker = ResponseTracker()
    tracker.update(T0, *_demand(T0, 18.0), True, PARAMS)
    flagged, now = _run(tracker, T0, 100, 18.0)
    flagged, now = _run(tracker, now, 5, 18.4)  # +0.4 K: tracking starts over
    flagged, now = _run(tracker, now, 100, 18.4)
    assert flagged == frozenset()


def test_tracker_clears_a_flag_on_warming_or_small_deficit() -> None:
    for temperature in (18.4, 20.8):
        tracker = ResponseTracker()
        tracker.update(T0, *_demand(T0, 18.0), True, PARAMS)
        flagged, now = _run(tracker, T0, 130, 18.0)
        assert flagged == {"kueche"}
        flagged, _ = _run(tracker, now, 5, temperature)
        assert flagged == frozenset()


def test_tracker_is_off_with_zero_time() -> None:
    params = ControlParams(no_response_time=timedelta(0))
    tracker = ResponseTracker()
    tracker.update(T0, *_demand(T0, 18.0), True, params)
    flagged, _ = _run(tracker, T0, 600, 18.0, params=params)
    assert flagged == frozenset()


def test_tracker_ignores_open_windows_and_solar_rooms() -> None:
    tracker = ResponseTracker()
    tracker.update(T0, *_demand(T0, 18.0, windows_open=(True,)), True, PARAMS)
    flagged, _ = _run(tracker, T0, 300, 18.0, windows_open=(True,))
    assert flagged == frozenset()

    tracker = ResponseTracker()
    now = T0
    flagged = frozenset()
    for _ in range(60):
        now += timedelta(minutes=5)
        rooms, by_id = _demand(now, 18.0)
        by_id = {k: v.__class__(**{**_fields(v), "solar_active": True}) for k, v in by_id.items()}
        flagged = tracker.update(now, rooms, by_id, True, PARAMS)
    assert flagged == frozenset()


def _fields(value: RoomInput) -> dict[str, object]:
    from dataclasses import fields

    return {f.name: getattr(value, f.name) for f in fields(value)}
