"""Shutter control: frost, evening, quiet period, sun, manual release."""

from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from custom_components.heat_conductor.core.shutters import (
    CoverInput,
    ForecastPoint,
    RoomShutterDecision,
    ShutterController,
    ShutterEnvironment,
    ShutterParams,
    ShutterReason,
    ShutterRoomInput,
    ShutterRuntime,
    ShutterWish,
)
from custom_components.heat_conductor.core.sleep import SleepSource, SleepState

TZ = ZoneInfo("Europe/Berlin")
DAY = datetime(2026, 12, 5, 0, 0, tzinfo=TZ)
COVER = "cover.bad"


def at(hour: int, minute: int = 0, days: int = 0) -> datetime:
    return DAY + timedelta(days=days, hours=hour, minutes=minute)


class Harness:
    """One room with one cover and a controller."""

    def __init__(self, position: float | None = 100.0, **room_kwargs) -> None:
        self.params = ShutterParams()
        self.controller = ShutterController(self.params)
        self.runtime = ShutterRuntime.from_params(self.params)
        self.position = position
        self.moving = False
        self.available = True
        self.window_open = False
        self.facade: float | None = None
        self.last: RoomShutterDecision | None = None

    def step(
        self,
        now: datetime,
        outdoor: float | None = 10.0,
        *,
        active: bool = True,
        elevation: float | None = None,
        azimuth: float | None = None,
        ratio: float | None = None,
        forecast: tuple[ForecastPoint, ...] = (),
        sleep: SleepState | None = None,
        follow: bool = True,
    ) -> RoomShutterDecision:
        room = ShutterRoomInput(
            "bad",
            (CoverInput(COVER, self.position, self.moving, self.available),),
            self.window_open,
            self.facade,
        )
        env = ShutterEnvironment(
            now, outdoor, forecast, elevation, azimuth, ratio, sleep or SleepState()
        )
        decision = self.controller.evaluate((room,), env, {"bad": self.runtime}, active)[0]
        if follow and decision.commands:  # the cover obeys at once
            self.position = decision.commands[0].position
        self.last = decision
        return decision

    def run(self, start: datetime, minutes: int, outdoor: float | None, **kwargs):
        """Evaluate every minute and return all commands as (time, position)."""
        sent = []
        for i in range(minutes + 1):
            now = start + timedelta(minutes=i)
            decision = self.step(now, outdoor, **kwargs)
            sent.extend((now, c.position) for c in decision.commands)
        return sent


def frost_forecast(
    start: datetime, low: float = -3.0, hours: int = 14
) -> tuple[ForecastPoint, ...]:
    return tuple(
        ForecastPoint(start + timedelta(hours=h), low if h >= 3 else 3.0, 5.0) for h in range(hours)
    )


def settle(h: Harness, now: datetime, outdoor: float) -> None:
    """Let the smoothed outdoor value follow quickly."""
    for i in range(3):
        h.step(now - timedelta(hours=3 - i), outdoor)


# -- frost during the day ---------------------------------------------------------


def test_frost_closes_and_warmth_reopens_to_saved_position() -> None:
    h = Harness(position=80.0)
    d = h.step(at(10), -2.0)
    assert d.wish is ShutterWish.CLOSED
    assert d.reason is ShutterReason.FROST
    assert [(c.entity_id, c.position) for c in d.commands] == [(COVER, 0.0)]
    assert h.runtime.covers[COVER].saved_position == 80.0

    assert h.step(at(11), -2.0).commands == ()
    d = h.run(at(12), 600, 8.0)  # warm for hours: the smoother follows
    assert d == [(d[0][0], 80.0)]
    assert h.position == 80.0
    assert not h.runtime.covers[COVER].closed_by_us


def test_hysteresis_keeps_the_wish_between_thresholds() -> None:
    h = Harness()
    h.step(at(10), -2.0)
    for i in range(1, 400, 5):  # settles at 1.5 degrees, between 0 and 3
        d = h.step(at(10, 0) + timedelta(minutes=i), 1.5)
    assert d.wish is ShutterWish.CLOSED
    assert d.commands == ()
    assert h.position == 0.0


def test_undecided_between_thresholds_does_nothing() -> None:
    h = Harness()
    d = h.step(at(10), 1.5)
    assert d.wish is ShutterWish.HOLD
    assert d.reason is ShutterReason.IDLE
    assert d.commands == ()


def test_outdoor_is_smoothed() -> None:
    h = Harness()
    h.step(at(10), 10.0)
    d = h.step(at(10, 5), -5.0)  # a short dip does not close
    assert d.wish is ShutterWish.OPEN
    assert d.commands == ()


def test_no_outdoor_holds() -> None:
    h = Harness()
    d = h.step(at(10), None)
    assert d.reason is ShutterReason.NO_DATA
    assert d.commands == ()
    assert h.runtime.wish is ShutterWish.HOLD


def test_missing_cover_data_gives_no_command() -> None:
    h = Harness(position=None)
    d = h.step(at(10), -2.0)
    assert d.commands == ()
    assert d.covers[0].reason is ShutterReason.NO_DATA
    h = Harness()
    h.available = False
    d = h.step(at(10), -2.0)
    assert d.commands == ()
    assert d.covers[0].reason is ShutterReason.UNAVAILABLE


# -- wind --------------------------------------------------------------------------


def test_wind_raises_the_close_threshold() -> None:
    windy = tuple(ForecastPoint(at(10) + timedelta(hours=h), 1.0, 35.0) for h in range(12))
    calm = tuple(ForecastPoint(at(10) + timedelta(hours=h), 1.0, 10.0) for h in range(12))

    h = Harness()
    d = h.step(at(10), 1.0, forecast=windy)
    assert d.effective_close_temp == 1.5
    assert d.wish is ShutterWish.CLOSED
    assert len(d.commands) == 1

    h = Harness()
    d = h.step(at(10), 1.0, forecast=calm)
    assert d.effective_close_temp == 0.0
    assert d.commands == ()


def test_wind_also_shifts_the_open_threshold() -> None:
    windy = tuple(ForecastPoint(at(10) + timedelta(hours=h), 4.0, 40.0) for h in range(12))
    h = Harness()
    h.step(at(10), -2.0)
    for i in range(0, 600, 10):
        d = h.step(at(11) + timedelta(minutes=i), 4.0, forecast=windy)
    assert d.wish is ShutterWish.CLOSED  # 4.0 is not above 3.0 + 1.5

    # without the wind, 4.0 degrees is warm enough the next morning
    sent = h.run(at(7, days=1), 300, 4.0)
    assert sent and sent[-1][1] == 100.0


# -- evening and the quiet period ---------------------------------------------------


def test_frost_expected_closes_in_the_evening_and_stays_quiet() -> None:
    h = Harness()
    forecast = frost_forecast(at(20))
    d = h.step(at(19, 59), 4.0, forecast=forecast)
    assert d.commands == ()
    d = h.step(at(20), 4.0, forecast=forecast)
    assert d.reason is ShutterReason.EVENING_FROST
    assert d.wish is ShutterWish.CLOSED
    assert d.quiet_until == at(7, days=1)
    assert [c.position for c in d.commands] == [0.0]

    # nothing moves overnight, even if it gets warm and the cover is touched
    sent = h.run(at(20, 1), 600, 12.0, forecast=forecast)
    assert sent == []
    h.position = 100.0  # somebody opens it during the night: no reaction
    assert h.step(at(3), 12.0).commands == ()
    assert h.last.reason is ShutterReason.EVENING_FROST


def test_no_frost_expected_keeps_shutters_open_overnight() -> None:
    h = Harness()
    mild = tuple(ForecastPoint(at(20) + timedelta(hours=x), 5.0, 5.0) for x in range(12))
    d = h.step(at(20), 4.0, forecast=mild)
    assert d.reason is ShutterReason.QUIET
    assert d.commands == ()
    # frost arrives unexpectedly: still no movement
    sent = h.run(at(21), 400, -8.0)
    assert sent == []
    assert h.position == 100.0


def test_evening_without_forecast_uses_the_current_value() -> None:
    h = Harness()
    d = h.step(at(20), -1.0)
    assert d.reason is ShutterReason.EVENING_FROST
    assert len(d.commands) == 1
    h2 = Harness()
    assert h2.step(at(20), 2.0).commands == ()


def test_dusk_triggers_before_the_evening_time() -> None:
    h = Harness()
    d = h.step(at(16, 30), 2.0, elevation=-1.0, forecast=frost_forecast(at(16, 30)))
    assert d.reason is ShutterReason.EVENING_FROST
    assert d.quiet_until == at(7, days=1)
    assert len(d.commands) == 1


def test_sun_below_horizon_in_the_morning_is_not_dusk() -> None:
    h = Harness()
    d = h.step(at(10), 5.0, elevation=-1.0)  # before 12:00 and after morning: no dusk
    assert d.quiet_until is None


def test_restart_deep_in_the_night_is_quiet_and_does_not_close() -> None:
    h = Harness()
    d = h.step(at(3), -4.0)
    assert d.reason is ShutterReason.QUIET
    assert d.quiet_until == at(7)
    assert d.commands == ()


def test_evening_closing_may_come_a_little_late() -> None:
    h = Harness()
    d = h.step(at(20, 45), -4.0)
    assert d.reason is ShutterReason.EVENING_FROST
    assert len(d.commands) == 1


def test_dusk_without_frost_does_not_start_the_quiet_period() -> None:
    h = Harness()
    d = h.step(at(16, 30), 5.0, elevation=-1.0)
    assert d.quiet_until is None
    assert d.reason is not ShutterReason.QUIET


def test_morning_ends_the_quiet_period_and_reopens_when_warm() -> None:
    h = Harness(position=60.0)
    forecast = frost_forecast(at(20))
    h.step(at(20), 2.0, forecast=forecast)
    assert h.position == 0.0
    d = h.step(at(6, 59, days=1), 9.0)
    assert d.reason is ShutterReason.EVENING_FROST
    assert h.runtime.quiet_until == at(7, days=1)
    sent = h.run(at(7, days=1), 400, 9.0)
    assert sent and sent[-1][1] == 60.0
    assert h.runtime.quiet_until is None


def test_morning_stays_closed_while_it_is_still_frosty() -> None:
    h = Harness()
    h.step(at(20), -2.0)
    sent = h.run(at(7, days=1), 200, -4.0)
    assert sent == []
    assert h.position == 0.0
    assert h.last.reason is ShutterReason.FROST


def test_sleep_state_extends_the_quiet_period() -> None:
    h = Harness()
    h.step(at(20), -2.0)
    asleep = SleepState(sleeping=True, source=SleepSource.SENSOR)
    d = h.step(at(7, 30, days=1), 10.0, sleep=asleep)
    assert d.reason is ShutterReason.EVENING_FROST
    assert d.commands == ()
    ends = SleepState(sleeping=True, source=SleepSource.WINDOW, ends_at=at(9, days=1))
    d = h.step(at(8, 30, days=1), 10.0, sleep=ends)
    assert d.commands == () and d.quiet_until == at(9, days=1)
    d = h.step(at(9, 1, days=1), 10.0, sleep=SleepState())
    assert d.reason is not ShutterReason.EVENING_FROST


def test_sleep_extension_is_capped() -> None:
    h = Harness()
    h.step(at(20), -2.0)
    asleep = SleepState(sleeping=True)
    h.step(at(9, days=1), 10.0, sleep=asleep)
    d = h.step(at(10, 30, days=1), 10.0, sleep=asleep)
    assert h.runtime.quiet_until is None
    assert d.reason is not ShutterReason.EVENING_FROST


def test_custom_evening_and_morning_across_midnight() -> None:
    h = Harness()
    h.runtime.evening, h.runtime.morning = 22 * 60 + 30, 5 * 60
    assert h.step(at(22, 29), -2.0).quiet_until is None
    d = h.step(at(22, 30), -2.0)
    assert d.quiet_until == at(5, days=1)
    assert h.step(at(23, 50), 10.0).quiet_until == at(5, days=1)
    assert h.step(at(5, 1, days=1), 10.0).quiet_until is None


def test_dst_change_night_ends_at_local_morning() -> None:
    day = datetime(2026, 3, 28, tzinfo=TZ)  # clocks go forward in the night
    h = Harness()
    d = h.step(day + timedelta(hours=20), -2.0)
    assert d.quiet_until is not None
    assert (d.quiet_until.date(), d.quiet_until.hour) == (day.date() + timedelta(days=1), 7)


def test_window_open_blocks_closing_then_it_closes_in_the_night() -> None:
    h = Harness()
    h.window_open = True
    d = h.step(at(20), -2.0)
    assert d.commands == ()
    assert d.reason is ShutterReason.WINDOW_OPEN
    assert d.wish is ShutterWish.CLOSED
    h.window_open = False  # closing is still due, even in the quiet period
    d = h.step(at(21), -2.0)
    assert [c.position for c in d.commands] == [0.0]
    assert h.step(at(22), -2.0).commands == ()


def test_window_open_allows_reopening() -> None:
    h = Harness()
    h.step(at(10), -2.0)
    h.window_open = True
    sent = h.run(at(11), 500, 10.0)
    assert sent and sent[-1][1] == 100.0


# -- sun -----------------------------------------------------------------------------


def test_sun_opens_in_frost_after_ten_stable_minutes_and_closes_again() -> None:
    h = Harness(position=70.0)
    h.step(at(9), -3.0)
    assert h.position == 0.0
    sun = {"elevation": 20.0}
    assert h.step(at(10), -3.0, **sun).commands == ()
    assert h.step(at(10, 9), -3.0, **sun).commands == ()
    d = h.step(at(10, 10), -3.0, **sun)
    assert d.reason is ShutterReason.SUN
    assert [c.position for c in d.commands] == [70.0]

    # sun gone: closed again once that is stable for ten minutes
    assert h.step(at(14), -3.0, elevation=5.0).commands == ()
    assert h.step(at(14, 9), -3.0, elevation=5.0).commands == ()
    d = h.step(at(14, 10), -3.0, elevation=5.0)
    assert d.reason is ShutterReason.FROST
    assert [c.position for c in d.commands] == [0.0]


def test_short_sun_does_not_flap() -> None:
    h = Harness()
    h.step(at(9), -3.0)
    h.step(at(10), -3.0, elevation=20.0)
    h.step(at(10, 5), -3.0, elevation=2.0)  # a cloud (or the horizon) resets the timer
    assert h.step(at(10, 12), -3.0, elevation=20.0).commands == ()
    assert h.runtime.sun_active is False


def test_sun_respects_azimuth_and_use_sun() -> None:
    h = Harness()
    h.facade = 180.0
    h.step(at(9), -3.0)
    h.step(at(10), -3.0, elevation=20.0, azimuth=270.0)  # 90 degrees off
    assert h.step(at(10, 11), -3.0, elevation=20.0, azimuth=270.0).commands == ()
    h.step(at(11), -3.0, elevation=20.0, azimuth=250.0)  # 70 degrees: ok
    assert h.step(at(11, 11), -3.0, elevation=20.0, azimuth=250.0).commands != ()

    h = Harness()
    h.runtime.use_sun = False
    h.step(at(9), -3.0)
    h.step(at(10), -3.0, elevation=30.0)
    assert h.step(at(10, 30), -3.0, elevation=30.0).commands == ()


def test_azimuth_wraps_around_north() -> None:
    h = Harness()
    h.facade = 350.0
    h.step(at(9), -3.0)
    h.step(at(10), -3.0, elevation=20.0, azimuth=20.0)
    assert h.step(at(10, 10), -3.0, elevation=20.0, azimuth=20.0).commands != ()


def test_sun_needs_enough_pv_when_configured() -> None:
    h = Harness()
    h.step(at(9), -3.0)
    h.step(at(10), -3.0, elevation=20.0, ratio=0.1)
    assert h.step(at(10, 11), -3.0, elevation=20.0, ratio=0.1).commands == ()
    h.step(at(11), -3.0, elevation=20.0, ratio=0.5)
    assert h.step(at(11, 10), -3.0, elevation=20.0, ratio=0.5).commands != ()


def test_sun_does_nothing_in_the_quiet_period() -> None:
    h = Harness()
    h.step(at(20), -3.0)
    sent = h.run(at(5, days=1), 100, -3.0, elevation=40.0)
    assert sent == []


def test_morning_sun_opens_despite_frost() -> None:
    h = Harness(position=90.0)
    h.step(at(20), -3.0)
    sent = h.run(at(7, days=1), 30, -3.0, elevation=15.0)
    assert sent and sent[-1][1] == 90.0


# -- only give back what we took ---------------------------------------------------------


def test_cover_already_closed_is_not_ours_and_never_reopened() -> None:
    h = Harness(position=3.0)
    d = h.step(at(10), -2.0)
    assert d.commands == ()
    assert d.covers[0].reason is ShutterReason.NOT_OURS
    sent = h.run(at(11), 600, 12.0)
    assert sent == []
    assert h.position == 3.0


def test_close_position_slit_counts_as_closed() -> None:
    h = Harness(position=14.0)
    h.runtime.close_position = 10.0
    assert h.step(at(10), -2.0).commands == ()  # 14 <= 10 + 5
    h = Harness(position=60.0)
    h.runtime.close_position = 10.0
    d = h.step(at(10), -2.0)
    assert d.commands[0].position == 10.0


def test_not_ours_cover_is_left_alone_when_opened_by_hand_in_the_same_frost() -> None:
    h = Harness(position=0.0)
    h.step(at(10), -2.0)
    h.position = 100.0
    assert h.step(at(12), -2.0).commands == ()


# -- manual wins ---------------------------------------------------------------------------


def test_manual_move_releases_the_cover_until_the_frost_is_over() -> None:
    h = Harness(position=100.0)
    h.step(at(10), -2.0)
    h.position = 60.0  # somebody opens it a bit
    d = h.step(at(10, 4), -2.0)
    assert d.covers[0].reason is ShutterReason.MANUAL
    assert d.commands == ()
    state = h.runtime.covers[COVER]
    assert state.released and not state.closed_by_us and state.saved_position is None

    # frost goes on, nothing happens, not even in the evening
    assert h.step(at(15), -2.0).commands == ()
    assert h.step(at(20), -2.0).commands == ()
    # warm period ends the frost event; the next frost may close it again
    h.run(at(8, days=1), 700, 10.0)
    assert not h.runtime.covers[COVER].released
    d = h.run(at(9, days=2), 60, -6.0)
    assert d and d[0][1] == 0.0


def test_manual_detection_waits_for_settling() -> None:
    h = Harness(position=100.0)
    h.step(at(10), -2.0)
    h.position = 50.0  # still on its way
    h.moving = True
    assert h.step(at(10, 5), -2.0).covers[0].reason is not ShutterReason.MANUAL
    h.moving = False
    assert h.step(at(10, 2), -2.0).covers[0].reason is not ShutterReason.MANUAL  # < 3 min
    assert h.step(at(10, 6), -2.0).covers[0].reason is ShutterReason.MANUAL


def test_small_deviation_is_not_manual() -> None:
    h = Harness(position=100.0)
    h.step(at(10), -2.0)
    h.position = 4.0
    assert h.step(at(10, 5), -2.0).covers[0].reason is not ShutterReason.MANUAL


def test_manual_close_after_our_reopen_is_not_fought() -> None:
    h = Harness(position=100.0)
    h.step(at(10), -2.0)
    h.run(at(11), 700, 10.0)
    assert h.position == 100.0
    h.position = 0.0  # the user closes it on a warm day
    assert h.run(at(23), 300, 10.0) == []


# -- rate limit and disabled --------------------------------------------------------------------


def test_same_cover_is_not_commanded_twice_within_ten_minutes() -> None:
    h = Harness(position=100.0)
    d = h.step(at(10), -2.0, follow=False)
    assert d.commands
    # the cover does not react and does not move: no repeated command
    assert h.step(at(10, 5), -2.0, follow=False).commands == ()


def test_target_change_is_allowed_inside_the_rate_limit() -> None:
    h = Harness(position=100.0)
    h.step(at(10), -2.0)
    h.window_open = False
    h.runtime.temp_wish = ShutterWish.OPEN  # frost over at once (e.g. changed by the sun)
    h.runtime.sun_active = True
    d = h.step(at(10, 4), -2.0)
    assert [c.position for c in d.commands] == [100.0]


def test_disabled_room_does_nothing() -> None:
    h = Harness()
    h.runtime.enabled = False
    d = h.step(at(10), -5.0)
    assert d.reason is ShutterReason.DISABLED
    assert d.commands == ()
    assert h.runtime.covers == {}


# -- master switch ---------------------------------------------------------------------------------


def test_master_off_plans_but_sends_nothing_and_remembers_nothing() -> None:
    h = Harness(position=80.0)
    d = h.step(at(10), -2.0, active=False)
    assert d.commands == ()
    assert d.wish is ShutterWish.CLOSED
    assert d.covers[0].target == 0.0
    assert h.runtime.covers == {}
    d = h.step(at(10, 1), -2.0, active=True)
    assert [c.position for c in d.commands] == [0.0]
    assert h.runtime.covers[COVER].saved_position == 80.0


# -- persistence -------------------------------------------------------------------------------------


def test_runtime_survives_to_dict_and_restore() -> None:
    h = Harness(position=75.0)
    h.runtime.close_temp = -1.0
    h.runtime.close_position = 10.0
    h.runtime.use_sun = False
    h.step(at(20), -5.0)
    data = h.runtime.to_dict()
    restored = ShutterRuntime.from_dict(data, ShutterParams())
    assert restored.to_dict() == data
    assert restored.close_temp == -1.0 and restored.use_sun is False
    assert restored.quiet_until == at(7, days=1)
    assert restored.covers[COVER].saved_position == 75.0

    h.runtime = restored  # a restart in the night: still quiet, reopens what it took
    h.controller = ShutterController(ShutterParams())
    assert h.step(at(23), 10.0).commands == ()
    sent = h.run(at(7, days=1), 400, 10.0)
    assert sent and sent[-1][1] == 75.0


def test_from_dict_tolerates_garbage() -> None:
    runtime = ShutterRuntime.from_dict(
        {"wish": "nonsense", "close_temp": "x", "quiet_until": "nope", "covers": {"a": {}}},
        ShutterParams(),
    )
    assert runtime.wish is ShutterWish.HOLD
    assert runtime.close_temp == 0.0
    assert runtime.quiet_until is None
    assert runtime.covers["a"].closed_by_us is False


def test_controller_smoothing_persists() -> None:
    c = ShutterController()
    c.smoother.update(-3.0, at(10))
    other = ShutterController()
    other.restore(c.to_dict())
    assert other.smoother.value == -3.0
    ShutterController().restore(None)
