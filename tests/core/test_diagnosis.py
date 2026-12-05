"""Plausibility checks with feedback from the boiler electronics."""

from __future__ import annotations

from datetime import timedelta

import pytest

from custom_components.heat_conductor.core.diagnosis import RELAY_FEEDBACK_DELAY, DiagnosisTracker

from .helpers import T0


def _update(tracker: DiagnosisTracker, now=T0, **kwargs):  # type: ignore[no-untyped-def]
    values = {
        "relay_on": True,
        "relay_feedback": True,
        "request_heat": True,
        "burner_on": None,
        "burner_lock": None,
        "winter_mode": None,
        "pump_on": None,
    }
    values.update(kwargs)
    return tracker.update(now, **values)


def test_relay_mismatch_only_after_the_delay() -> None:
    """The boiler needs a moment to report a switched relay."""
    tracker = DiagnosisTracker()
    assert not _update(tracker, relay_feedback=False).relay_mismatch
    later = T0 + RELAY_FEEDBACK_DELAY
    assert _update(tracker, later, relay_feedback=False).relay_mismatch


def test_matching_feedback_resets_the_mismatch() -> None:
    """Agreement in between restarts the timer."""
    tracker = DiagnosisTracker()
    _update(tracker, relay_feedback=False)
    _update(tracker, T0 + timedelta(minutes=1), relay_feedback=True)
    result = _update(tracker, T0 + RELAY_FEEDBACK_DELAY, relay_feedback=False)
    assert not result.relay_mismatch


def test_no_mismatch_without_feedback() -> None:
    """Without a feedback entity nothing is claimed."""
    tracker = DiagnosisTracker()
    _update(tracker, relay_feedback=None)
    assert not _update(tracker, T0 + timedelta(hours=1), relay_feedback=None).relay_mismatch


def test_burner_lock_explains_a_cold_burner() -> None:
    """A running lock time with the burner off counts as locked."""
    tracker = DiagnosisTracker()
    locked = _update(tracker, burner_on=False, burner_lock=4.0)
    assert locked.burner_locked
    assert locked.burner_lock_minutes == 4.0
    assert not _update(tracker, burner_on=False, burner_lock=0.0).burner_locked
    assert not _update(tracker, burner_on=True, burner_lock=4.0).burner_locked


def test_summer_mode_is_only_a_conflict_while_heat_is_needed() -> None:
    """Summer mode is fine as long as HeatConductor does not want heat."""
    tracker = DiagnosisTracker()
    assert _update(tracker, winter_mode=False, request_heat=True).summer_mode_conflict
    assert not _update(tracker, winter_mode=False, request_heat=False).summer_mode_conflict
    assert not _update(tracker, winter_mode=True, request_heat=True).summer_mode_conflict
    assert not _update(tracker, winter_mode=None, request_heat=True).summer_mode_conflict


def _flow(tracker: DiagnosisTracker, start, minutes: int, pipe: float, boiler: float, pump=True):  # type: ignore[no-untyped-def]
    """Feed flow readings every five minutes and return the last diagnosis."""
    result = None
    for step in range(0, minutes + 1, 5):
        result = _update(
            tracker,
            start + timedelta(minutes=step),
            pump_on=pump,
            pipe_flow=pipe,
            boiler_flow=boiler,
            pipe_return=40.0,
        )
    return result


def test_boiler_spread_uses_the_pipe_return_without_a_boiler_return() -> None:
    """The boiler has no return sensor, so the pipe return is used."""
    result = _update(DiagnosisTracker(), boiler_flow=55.0, pipe_return=41.0, pump_on=True)
    assert result.boiler_spread == 14.0
    assert (
        _update(DiagnosisTracker(), boiler_flow=55.0, pipe_return=41.0, pump_on=False).boiler_spread
        is None
    )


def test_constant_offset_is_learned_and_not_suspicious() -> None:
    """A pipe sensor 3 K below the boiler sensor is normal."""
    tracker = DiagnosisTracker()
    result = _flow(tracker, T0, 120, pipe=52.0, boiler=55.0)
    assert result.flow_deviation == -3.0
    assert result.flow_deviation_typical == -3.0
    assert not result.flow_sensor_suspect


def test_changed_offset_becomes_suspicious_after_a_while() -> None:
    """A clamp sensor that came loose reads far too low."""
    tracker = DiagnosisTracker()
    _flow(tracker, T0, 120, pipe=52.0, boiler=55.0)
    early = _flow(tracker, T0 + timedelta(minutes=125), 20, pipe=40.0, boiler=55.0)
    assert not early.flow_sensor_suspect
    late = _flow(tracker, T0 + timedelta(minutes=150), 30, pipe=40.0, boiler=55.0)
    assert late.flow_sensor_suspect
    # The faulty readings did not teach the offset.
    assert abs(late.flow_deviation_typical + 3.0) < 0.01


def test_no_learning_without_circulation() -> None:
    """With the pump off the pipe cools down, that is no sensor fault."""
    tracker = DiagnosisTracker()
    result = _flow(tracker, T0, 120, pipe=30.0, boiler=55.0, pump=False)
    assert result.flow_deviation_typical is None
    assert not result.flow_sensor_suspect


def test_learned_offset_survives_a_restart() -> None:
    """The offset is persisted."""
    tracker = DiagnosisTracker()
    _flow(tracker, T0, 120, pipe=52.0, boiler=55.0)
    restored = DiagnosisTracker()
    restored.restore(tracker.to_dict())
    assert restored.flow_offset == tracker.flow_offset
    assert restored.flow_offset_samples == tracker.flow_offset_samples


# -- circulation -------------------------------------------------------------------


def _temps(tracker: DiagnosisTracker, now, **kwargs):  # type: ignore[no-untyped-def]
    return _update(
        tracker,
        now,
        pipe_flow=40.0,
        boiler_flow=47.0,
        pipe_return=35.0,
        boiler_return=37.0,
        **kwargs,
    )


def test_deviations_follow_a_known_pump() -> None:
    tracker = DiagnosisTracker()
    running = _temps(tracker, T0, pump_on=True, burner_on=False)
    assert running.flow_deviation == -7.0
    assert running.return_deviation == -2.0
    assert running.boiler_spread == 10.0
    stopped = _temps(tracker, T0 + timedelta(minutes=1), pump_on=False, burner_on=True)
    assert stopped.flow_deviation is None
    assert stopped.return_deviation is None
    assert stopped.boiler_spread is None


def test_without_pump_sensor_the_burner_and_its_overrun_decide() -> None:
    tracker = DiagnosisTracker()
    assert _temps(tracker, T0, burner_on=True).flow_deviation == -7.0
    off = T0 + timedelta(minutes=1)
    assert _temps(tracker, off, burner_on=False).flow_deviation == -7.0  # overrun
    assert _temps(tracker, T0 + timedelta(minutes=9), burner_on=False).flow_deviation == -7.0
    cold = _temps(tracker, T0 + timedelta(minutes=11), burner_on=False)
    assert cold.flow_deviation is None
    assert cold.return_deviation is None
    assert cold.boiler_spread is None
    # Even an open release does not count while the burner is known to be off.
    assert _temps(tracker, T0 + timedelta(minutes=12), burner_on=False).flow_deviation is None


def test_burner_never_seen_on_does_not_circulate() -> None:
    tracker = DiagnosisTracker()
    assert _temps(tracker, T0, burner_on=False).flow_deviation is None


def test_unknown_burner_follows_the_release() -> None:
    tracker = DiagnosisTracker()
    assert _temps(tracker, T0, burner_on=None, request_heat=True).flow_deviation == -7.0
    assert _temps(tracker, T0, burner_on=None, request_heat=False).flow_deviation is None


def test_offset_is_only_learned_while_water_circulates() -> None:
    tracker = DiagnosisTracker()
    now = T0
    for _ in range(20):  # a cold pipe next to a warm boiler sensor must not teach an offset
        _temps(tracker, now, burner_on=False)
        now += timedelta(minutes=6)
    assert tracker.flow_offset_samples == 0
    for _ in range(14):
        result = _temps(tracker, now, burner_on=True)
        now += timedelta(minutes=6)
    assert tracker.flow_offset_samples >= 12
    assert result.flow_deviation_typical == pytest.approx(-7.0)
