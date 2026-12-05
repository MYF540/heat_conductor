"""Shutter control inside the engine pipeline."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from custom_components.heat_conductor.core.engine import HeatingEngine
from custom_components.heat_conductor.core.models import ControlParams
from custom_components.heat_conductor.core.shutters import (
    CoverInput,
    ForecastPoint,
    ShutterParams,
    ShutterReason,
    ShutterRoomInput,
    ShutterWish,
)

from .helpers import fresh
from .test_engine_vacation import snapshot

TZ = ZoneInfo("Europe/Berlin")
DAY = datetime(2026, 12, 5, tzinfo=TZ)


def shutter_snapshot(
    now: datetime, outdoor: float, *, enabled: bool = True, position: float = 90.0
):
    snap = snapshot(now, present=True)
    return replace(
        snap,
        outdoor_sensors=(fresh(outdoor, now),),
        shutter_rooms=(ShutterRoomInput("bad", (CoverInput("cover.bad", position),)),),
        shutter_control_enabled=enabled,
        forecast_points=(ForecastPoint(now + timedelta(hours=2), -4.0, 10.0),),
    )


def test_frost_produces_a_command_only_with_the_master_switch() -> None:
    engine = HeatingEngine(ControlParams())
    now = DAY + timedelta(hours=10)

    planned = engine.evaluate(shutter_snapshot(now, -3.0, enabled=False))
    assert planned.shutter("bad").wish is ShutterWish.CLOSED
    assert planned.shutter("bad").reason is ShutterReason.FROST
    assert planned.shutter_commands == ()
    assert engine.shutter_runtime("bad").covers == {}

    result = engine.evaluate(shutter_snapshot(now + timedelta(minutes=1), -3.0))
    assert [(c.entity_id, c.position) for c in result.shutter_commands] == [("cover.bad", 0.0)]
    assert result.shutter("bad").commands == result.shutter_commands


def test_without_shutter_rooms_nothing_happens() -> None:
    engine = HeatingEngine(ControlParams())
    result = engine.evaluate(snapshot(DAY + timedelta(hours=10), present=True))
    assert result.shutters == ()
    assert result.shutter_commands == ()
    assert result.shutter("bad") is None


def test_shutter_settings_use_global_defaults_and_params_update() -> None:
    engine = HeatingEngine(
        ControlParams(),
        shutter_params=ShutterParams(default_close_temp=-2.0, default_evening=21 * 60),
    )
    runtime = engine.shutter_runtime("bad")
    assert (runtime.close_temp, runtime.evening) == (-2.0, 21 * 60)
    assert engine.shutter_runtime("bad") is runtime

    # new rooms get new defaults, the smoothing is replaced without losing the value
    engine.evaluate(shutter_snapshot(DAY + timedelta(hours=10), 5.0))
    engine.update_params(
        ControlParams(),
        engine.energy.params,
        engine.setpoint_params,
        engine.solar_reference,
        shutter_params=ShutterParams(default_open_temp=5.0, smoothing=timedelta(minutes=10)),
    )
    assert engine.shutters.smoother.value == 5.0
    assert engine.shutter_runtime("kitchen").open_temp == 5.0


def test_state_survives_a_restart() -> None:
    engine = HeatingEngine(ControlParams())
    engine.shutter_runtime("bad").close_position = 10.0
    evening = DAY + timedelta(hours=20)
    engine.evaluate(shutter_snapshot(evening, -3.0))
    data = engine.to_dict()

    fresh_engine = HeatingEngine(ControlParams())
    fresh_engine.restore(data)
    runtime = fresh_engine.shutter_runtime("bad")
    assert runtime.close_position == 10.0
    assert runtime.covers["cover.bad"].saved_position == 90.0
    assert runtime.quiet_until == DAY + timedelta(days=1, hours=7)
    assert fresh_engine.shutters.smoother.value == -3.0

    # still quiet during the night, reopens the next morning
    night = fresh_engine.evaluate(shutter_snapshot(DAY + timedelta(hours=23), 8.0, position=10.0))
    assert night.shutter_commands == ()
    morning = DAY + timedelta(days=1, hours=7)
    for i in range(300):
        result = fresh_engine.evaluate(
            shutter_snapshot(morning + timedelta(minutes=i), 8.0, position=10.0)
        )
        if result.shutter_commands:
            assert result.shutter_commands[0].position == 90.0
            break
    else:
        raise AssertionError("no reopen command")


def test_restore_of_old_data_without_shutters() -> None:
    engine = HeatingEngine(ControlParams())
    engine.restore({})
    assert engine.shutter_runtime("bad").enabled is True
