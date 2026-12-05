"""Rooms that do not reach their target."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, datetime, timedelta

from custom_components.heat_conductor.core.engine import HeatingEngine
from custom_components.heat_conductor.core.learning import Learner
from custom_components.heat_conductor.core.models import ControlParams, OperatingMode
from custom_components.heat_conductor.core.reachability import (
    ADVICE_LOWER_TARGET,
    ADVICE_RAISE_CURVE,
    ADVICE_RAISE_WEIGHT,
    DayStats,
    ReachabilityTracker,
    ReachSample,
    RoomReachability,
    advise,
)

from .helpers import T0, fresh, room
from .test_engine_vacation import snapshot

TODAY = date(2026, 11, 20)


def _fill(
    tracker: ReachabilityTracker,
    room_id: str = "bad",
    *,
    short_days: int,
    days: int = 7,
    heated: float = 600.0,
    short: float = 300.0,
    deficit: float = 1.0,
) -> None:
    """The last ``days`` days, the most recent ``short_days`` of them short."""
    for offset in range(1, days + 1):
        is_short = offset <= short_days
        tracker.days.setdefault(room_id, {})[TODAY - timedelta(days=offset)] = DayStats(
            heated, short if is_short else 0.0, short * deficit if is_short else 0.0
        )


def test_minutes_are_counted_per_day() -> None:
    tracker = ReachabilityTracker()
    start = datetime(2026, 11, 2, 23, 40, tzinfo=T0.tzinfo)
    states = [
        ReachSample("bad", True, deficit=1.0, demand=0.9),  # short
        ReachSample("bad", True, deficit=0.3, demand=0.9),  # warm enough
        ReachSample("bad", True, deficit=1.0, demand=0.5),  # demand too low
        ReachSample("bad", False, deficit=2.0, demand=1.0),  # not heated: ignored
    ]
    tracker.update(start, states[:1])  # first call only sets the clock
    tracker.update(start + timedelta(minutes=10), states[:1])
    tracker.update(start + timedelta(minutes=20), states[1:2])  # crosses midnight
    tracker.update(start + timedelta(minutes=30), states[2:3])
    tracker.update(start + timedelta(minutes=40), states[3:])
    day1 = tracker.days["bad"][date(2026, 11, 2)]
    day2 = tracker.days["bad"][date(2026, 11, 3)]
    assert (day1.heated, day1.short, day1.deficit) == (10.0, 10.0, 10.0)
    assert (day2.heated, day2.short) == (20.0, 0.0)


def test_long_gaps_are_not_counted() -> None:
    tracker = ReachabilityTracker()
    sample = [ReachSample("bad", True, 1.0, 1.0)]
    tracker.update(T0, sample)
    tracker.update(T0 + timedelta(hours=5), sample)
    assert tracker.days["bad"][T0.date()].heated == 15.0


def test_old_days_are_dropped() -> None:
    tracker = ReachabilityTracker()
    tracker.days["bad"] = {T0.date() - timedelta(days=20): DayStats(600.0, 0.0, 0.0)}
    sample = [ReachSample("bad", True, 0.0, 0.0)]
    tracker.update(T0, sample)
    tracker.update(T0 + timedelta(minutes=5), sample)
    assert list(tracker.days["bad"]) == [T0.date()]


def test_five_of_seven_days_flag_the_room() -> None:
    tracker = ReachabilityTracker()
    _fill(tracker, short_days=5)
    verdict = tracker.assess("bad", TODAY)
    assert verdict.unreachable
    assert verdict.short_share == 5 * 300 / (7 * 600)
    assert verdict.short_deficit == 1.0


def test_four_of_seven_days_do_not() -> None:
    tracker = ReachabilityTracker()
    _fill(tracker, short_days=4)
    assert not tracker.assess("bad", TODAY).unreachable


def test_today_is_not_judged() -> None:
    tracker = ReachabilityTracker()
    _fill(tracker, short_days=5)
    tracker.days["bad"][TODAY] = DayStats(600.0, 0.0, 0.0)
    assert tracker.assess("bad", TODAY).unreachable


def test_days_with_little_heating_neither_count_for_nor_against() -> None:
    tracker = ReachabilityTracker()
    _fill(tracker, short_days=5, days=5)  # five short days
    for offset in (6, 7):  # two nearly unheated days
        tracker.days["bad"][TODAY - timedelta(days=offset)] = DayStats(100.0, 0.0, 0.0)
    verdict = tracker.assess("bad", TODAY)
    assert verdict.unreachable
    assert verdict.short_share == 0.5  # the short days are not diluted
    # ... and short days with too little heating do not count towards the five
    other = ReachabilityTracker()
    _fill(other, short_days=4)
    other.days["bad"][TODAY - timedelta(days=5)] = DayStats(300.0, 300.0, 300.0)
    assert not other.assess("bad", TODAY).unreachable


def test_flag_clears_when_the_days_get_better() -> None:
    tracker = ReachabilityTracker()
    _fill(tracker, short_days=7)
    assert tracker.assess("bad", TODAY).unreachable
    assert not tracker.assess("bad", TODAY + timedelta(days=3)).unreachable
    _fill(tracker, short_days=2)
    assert not tracker.assess("bad", TODAY).unreachable


def test_no_data_gives_no_share() -> None:
    verdict = ReachabilityTracker().assess("bad", TODAY)
    assert not verdict.unreachable
    assert verdict.short_share is None


def test_persistence_round_trip() -> None:
    learner = Learner()
    _fill(learner.reachability, short_days=6)
    restored = Learner.from_dict(learner.to_dict())
    assert restored.reachability.to_dict() == learner.reachability.to_dict()
    assert restored.reachability.assess("bad", TODAY) == learner.reachability.assess("bad", TODAY)
    restored.reset("bad")
    assert "bad" not in restored.reachability.days


def test_restore_ignores_garbage() -> None:
    tracker = ReachabilityTracker.from_dict({"bad": {"nonsense": {}, "2026-11-01": None}, "x": 1})
    assert tracker.days == {}


VERDICT = RoomReachability("bad", True, 0.6, 1.3)


def test_advice_raise_curve_with_value() -> None:
    curve = {"ready": True, "curve_setting": 1.4, "suggested_setting": 1.6, "shift": 3.0}
    result = advise(VERDICT, weight=1.0, comfort=21.0, curve=curve)
    assert result.advice == ADVICE_RAISE_CURVE
    assert result.suggestion == 0.2


def test_advice_raise_curve_without_curve_number() -> None:
    curve = {"ready": True, "curve_setting": None, "suggested_setting": None, "shift": 2.0}
    result = advise(VERDICT, weight=3.0, comfort=21.0, curve=curve)
    assert result.advice == ADVICE_RAISE_CURVE
    assert result.suggestion is None


def test_advice_raise_weight_when_the_curve_is_fine() -> None:
    curve = {"ready": True, "curve_setting": 1.4, "suggested_setting": 1.2, "shift": -2.0}
    for current in (curve, None, {"ready": False}):
        result = advise(VERDICT, weight=1.0, comfort=21.0, curve=current)
        assert (result.advice, result.suggestion) == (ADVICE_RAISE_WEIGHT, 2.0)


def test_advice_lower_target_when_weight_is_already_high() -> None:
    result = advise(VERDICT, weight=2.0, comfort=21.0, curve=None)
    assert result.advice == ADVICE_LOWER_TARGET
    assert result.suggestion == 19.5  # 21 - 1.3 = 19.7, rounded to 0.5


def _engine_days(days: int, *, temperature: float, mode: OperatingMode = OperatingMode.AUTO):
    # The "does not respond" detection would exclude a room that never warms up.
    engine = HeatingEngine(ControlParams(no_response_time=timedelta(0)))
    moment, result = T0, None
    for _ in range(days * 144):
        base = snapshot(moment, present=True)
        result = engine.evaluate(
            replace(
                base,
                mode=mode,
                rooms=(
                    room(
                        "Bad",
                        room_temperature=fresh(temperature, moment),
                        targets=(fresh(21.0, moment),),
                        valves=(fresh(1.0, moment),),
                    ),
                ),
            )
        )
        moment += timedelta(minutes=10)
    return result


def test_room_one_kelvin_below_target_is_flagged_after_a_week() -> None:
    assert _engine_days(4, temperature=20.0).room_reachability("bad").unreachable is False
    result = _engine_days(9, temperature=20.0)
    verdict = result.room_reachability("bad")
    assert verdict.unreachable
    assert verdict.short_share > 0.9
    assert verdict.short_deficit == 1.0
    assert verdict.advice == ADVICE_RAISE_WEIGHT  # weight 1, no curve evidence
    assert result.reachability == (verdict,)


def test_warm_room_is_not_flagged() -> None:
    verdict = _engine_days(9, temperature=21.0).room_reachability("bad")
    assert not verdict.unreachable
    assert verdict.short_share == 0.0


def test_off_mode_is_not_counted() -> None:
    verdict = _engine_days(9, temperature=20.0, mode=OperatingMode.OFF).room_reachability("bad")
    assert not verdict.unreachable
    assert verdict.short_share is None
