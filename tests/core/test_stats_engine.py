"""Tests for daily counters and the engine pipeline."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from custom_components.heat_conductor.core.engine import EngineSnapshot, HeatingEngine
from custom_components.heat_conductor.core.models import ControlParams, OperatingMode, RoomKind
from custom_components.heat_conductor.core.stats import DailyRuntime, ReleaseTracker

from .helpers import T0, fresh, room


def test_daily_runtime_counts_starts_and_time() -> None:
    stats = DailyRuntime()
    stats.update(T0, False)
    stats.update(T0 + timedelta(minutes=1), True)
    snap = stats.update(T0 + timedelta(minutes=31), False)
    assert snap.starts == 1
    assert snap.runtime == timedelta(minutes=30)


def test_daily_runtime_resets_at_midnight() -> None:
    stats = DailyRuntime()
    late = datetime(2026, 11, 2, 23, 50, tzinfo=UTC)
    stats.update(late, False)
    stats.update(late + timedelta(minutes=5), True)
    snap = stats.update(late + timedelta(minutes=20), True)
    assert snap.starts == 0
    assert snap.runtime == timedelta(minutes=10)


def _snapshot(now: datetime, valve: float) -> EngineSnapshot:
    return EngineSnapshot(
        now=now,
        rooms=(
            room(
                "Bad",
                thermostat_temperatures=(fresh(19.3, now),),
                targets=(fresh(21.0, now),),
                valves=(fresh(valve, now),),
            ),
            room("Schlafzimmer", kind=RoomKind.MONITOR, room_temperature=fresh(17.0, now)),
        ),
        outdoor_sensors=(fresh(3.0, now),),
        weather_temperature=None,
        flow_temperature=fresh(45.0, now),
        return_temperature=fresh(38.0, now),
        gas_flow=fresh(1.2, now),
        gas_meter=None,
        burner_on=None,
        relay_on=None,
        mode=OperatingMode.AUTO,
        automation_enabled=True,
        actuator_active=False,
    )


def test_engine_end_to_end_and_persistence() -> None:
    engine = HeatingEngine(ControlParams())
    result = engine.evaluate(_snapshot(T0, 1.0))
    assert result.decision.request_heat
    assert result.demand.total == 1.0
    assert result.spread == 7.0
    assert result.burner_active is True
    assert result.outdoor.value == 3.0
    assert result.room("schlafzimmer") is not None

    restored = HeatingEngine(ControlParams())
    restored.restore(engine.to_dict())
    assert restored.boiler.is_on
    assert restored.outdoor_smoother.value == 3.0
    assert result.energy.burner_power is not None


def test_release_counts_one_when_running_at_midnight() -> None:
    stats = DailyRuntime(carry_over=True)
    late = datetime(2026, 11, 2, 23, 50, tzinfo=UTC)
    stats.update(late, False)
    stats.update(late + timedelta(minutes=5), True)
    snap = stats.update(late + timedelta(minutes=20), True)
    assert snap.starts == 1
    assert snap.runtime == timedelta(minutes=10)
    # A second release is added; one that ended before midnight is not carried.
    stats.update(late + timedelta(minutes=30), False)
    stats.update(late + timedelta(minutes=40), True)
    assert stats.snapshot().starts == 2
    plain = DailyRuntime(carry_over=True)
    plain.update(late, True)
    plain.update(late + timedelta(minutes=5), False)
    assert plain.update(late + timedelta(minutes=20), False).starts == 0


def test_release_tracker_longest_and_burner_starts() -> None:
    tracker = ReleaseTracker()
    tracker.update(T0, False, 0)
    tracker.update(T0 + timedelta(minutes=10), True, 0)
    running = tracker.update(T0 + timedelta(minutes=40), True, 2)
    assert running.longest == timedelta(minutes=30)
    assert running.running == timedelta(minutes=30)
    assert running.max_burner_starts == 2
    ended = tracker.update(T0 + timedelta(minutes=50), False, 0)
    assert ended.running is None
    assert ended.longest == timedelta(minutes=40)
    assert ended.max_burner_starts == 2
    tracker.update(T0 + timedelta(minutes=60), True, 1)
    shorter = tracker.update(T0 + timedelta(minutes=70), False, 0)
    assert shorter.longest == timedelta(minutes=40)  # the maximum stays
    assert shorter.max_burner_starts == 2


def test_release_tracker_crossing_midnight() -> None:
    tracker = ReleaseTracker()
    late = datetime(2026, 11, 2, 22, 0, tzinfo=UTC)
    tracker.update(late, False, 0)
    tracker.update(late + timedelta(minutes=30), True, 1)
    # Next day: yesterday's release still runs and counts with its full length so far.
    morning = tracker.update(late + timedelta(hours=8), True, 3)
    assert morning.longest == timedelta(hours=7, minutes=30)
    assert morning.max_burner_starts == 3
    ended = tracker.update(late + timedelta(hours=10), False, 0)
    assert ended.longest == timedelta(hours=9, minutes=30)
    # The day after neither the length nor the starts carry over.
    nxt = tracker.update(late + timedelta(hours=26), False, 0)
    assert nxt.longest == timedelta(0)
    assert nxt.max_burner_starts == 0


def test_release_tracker_persistence() -> None:
    tracker = ReleaseTracker()
    tracker.update(T0, True, 2)
    tracker.update(T0 + timedelta(hours=1), True, 3)
    restored = ReleaseTracker()
    restored.restore(tracker.to_dict())
    snap = restored.update(T0 + timedelta(hours=2), True, 0)
    assert snap.running == timedelta(hours=2)
    assert snap.max_burner_starts == 3
    restored.restore({"day": "kaputt"})
    restored.restore(None)
