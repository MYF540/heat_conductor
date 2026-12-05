"""Export: resampling and CSV/JSON rendering."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone

import pytest

from custom_components.heat_conductor.core.export import (
    BOM,
    ResampledSeries,
    SeriesInfo,
    StatRow,
    binary_to_number,
    build_grid,
    floor_to_interval,
    format_cell,
    format_number,
    parse_value,
    raw_to_json,
    resample,
    statistics_to_json,
    write_changelog_csv,
    write_learning_csv,
    write_statistics_csv,
    write_wide_csv,
)

T0 = datetime(2026, 12, 5, 12, 0, tzinfo=UTC)
CET = timezone(timedelta(hours=1))
TEMP = SeriesInfo("t", "Temperatur", "sensor.t", "°C", True)
BURNER = SeriesInfo("b", "Brenner", "binary_sensor.b", None, False)


def at(minutes: float) -> datetime:
    return T0 + timedelta(minutes=minutes)


def test_parse_value() -> None:
    assert parse_value("21.5", True) == 21.5
    assert parse_value("21,5", True) == 21.5
    for raw in (None, "unknown", "unavailable", "", "abc", "nan", "inf"):
        assert parse_value(raw, True) is None
    assert parse_value("unavailable", False) is None
    assert parse_value("on", False) == "on"


def test_grid_and_floor() -> None:
    assert floor_to_interval(at(7), 900) == T0
    grid = build_grid(T0, at(60), 900)
    assert grid == [at(0), at(15), at(30), at(45)]
    assert build_grid(T0, T0, 900) == []
    with pytest.raises(ValueError):
        build_grid(T0, at(60), 0)


def test_numeric_time_weighted_mean() -> None:
    points = [(at(-30), "10"), (at(5), "20")]
    values = resample(points, build_grid(T0, at(30), 900), 900, at(30), True)
    # 5 min at 10, 10 min at 20 -> 16.666..; second bucket constant 20.
    assert values[0] == pytest.approx((5 * 10 + 10 * 20) / 15)
    assert values[1] == 20


def test_numeric_gap_before_first_value_is_empty_or_partial() -> None:
    points = [(at(10), "20")]
    values = resample(points, build_grid(T0, at(30), 900), 900, at(30), True)
    assert values[0] == 20  # mean over the valid 5 minutes only
    assert values[1] == 20
    assert resample([(at(40), "1")], [T0], 900, at(15), True) == [None]
    assert resample([], [T0], 900, at(15), True) == [None]


def test_unavailable_is_empty_and_excluded_from_mean() -> None:
    points = [(at(-5), "10"), (at(5), "unavailable"), (at(10), "30")]
    values = resample(points, build_grid(T0, at(30), 900), 900, at(30), True)
    assert values[0] == pytest.approx((5 * 10 + 5 * 30) / 10)
    only_gap = [(at(-5), "unknown")]
    assert resample(only_gap, [T0], 900, at(15), True) == [None]


def test_last_bucket_clipped_to_end() -> None:
    points = [(at(-1), "10"), (at(5), "20")]
    values = resample(points, [T0], 900, at(10), True)
    assert values == [pytest.approx(15.0)]


def test_hold_for_text_and_binary() -> None:
    points = [(at(-5), "off"), (at(20), "on"), (at(21), "unavailable"), (at(50), "off")]
    values = resample(points, build_grid(T0, at(60), 900), 900, at(60), False)
    # the value valid at bucket start counts; changes inside a bucket are not visible
    assert values == ["off", "off", None, None]
    grid = [at(0), at(20), at(55)]
    assert resample(points, grid, 900, at(70), False) == ["off", "on", "off"]
    assert resample([(at(5), "on")], build_grid(T0, at(30), 900), 900, at(30), False) == [
        None,
        "on",
    ]


def test_unsorted_input_is_sorted() -> None:
    points = [(at(5), "20"), (at(-5), "10")]
    assert resample(points, [at(10)], 900, at(25), True) == [20]


def test_number_formatting() -> None:
    assert format_number(21.5) == "21,5"
    assert format_number(21.5, ".") == "21.5"
    assert format_number(3.0) == "3"
    assert format_number(-0.0000001) == "0"
    assert format_number(12345.678901) == "12345,678901"
    assert format_cell(None) == ""
    assert format_cell("on") == "1"
    assert format_cell("Off") == "0"
    assert format_cell(True) == "1"
    assert format_cell("heating") == "heating"


def test_wide_csv_german_defaults() -> None:
    grid = build_grid(T0, at(30), 900)
    series = [
        ResampledSeries(TEMP, [21.5, None]),
        ResampledSeries(BURNER, ["on", "off"]),
    ]
    text = write_wide_csv(grid, series, CET)
    assert text.startswith(BOM)
    lines = text.removeprefix(BOM).split("\r\n")
    assert lines[0] == "Zeit;Temperatur [°C];Brenner"
    assert lines[1] == "2026-12-05 13:00;21,5;1"
    assert lines[2] == "2026-12-05 13:15;;0"
    assert lines[3] == ""


def test_wide_csv_options_and_quoting() -> None:
    text = write_wide_csv(
        [T0], [ResampledSeries(TEMP, [1.25]), ResampledSeries(BURNER, ["a,b"])], UTC, ",", "."
    )
    lines = text.removeprefix(BOM).split("\r\n")
    assert lines[0] == "Zeit,Temperatur [°C],Brenner"
    assert lines[1] == '2026-12-05 12:00,1.25,"a,b"'


def test_wide_csv_empty() -> None:
    assert write_wide_csv([], [], UTC) == BOM + "Zeit\r\n"


def test_statistics_csv() -> None:
    gas = SeriesInfo("g", "Gas", "sensor.g", "m³", True)
    data = [
        (TEMP, [StatRow(T0, mean=20.5, min=19.0, max=22.0), StatRow(at(60), 21.0, 20.0, 22.5)]),
        (gas, [StatRow(at(60), 1.0, 1.0, 1.0, state=100.5, sum=3.0)]),
    ]
    lines = write_statistics_csv(data, CET).removeprefix(BOM).split("\r\n")
    assert lines[0] == (
        "Zeit;Temperatur [°C] Mittel;Temperatur [°C] Min;Temperatur [°C] Max;"
        "Gas [m³] Mittel;Gas [m³] Min;Gas [m³] Max;Gas [m³] Stand;Gas [m³] Summe"
    )
    assert lines[1] == "2026-12-05 13:00;20,5;19;22;;;;;"
    assert lines[2] == "2026-12-05 14:00;21;20;22,5;1;1;1;100,5;3"


def test_learning_and_changelog_csv() -> None:
    learning = write_learning_csv(
        [
            {"room": "Bad", "day": "2026-12-04", "heat_rate": 1.234, "cooling_tau": None},
            {"room": "Bad", "day": "2026-12-05", "heat_rate": 1.5, "cooling_tau": 30.25},
        ]
    )
    lines = learning.removeprefix(BOM).split("\r\n")
    assert lines[0] == "Raum;Tag;Aufheizrate [K/h];Auskühl-Zeitkonstante [h]"
    assert lines[1] == "Bad;2026-12-04;1,234;"
    assert lines[2] == "Bad;2026-12-05;1,5;30,25"

    log = write_changelog_csv(
        [
            {
                "time": "2026-12-05T12:00:00+00:00",
                "user": None,
                "key": "min_run",
                "old": 30,
                "new": 40.5,
            },
            {"time": "2026-12-05T12:05:00", "user": "Anna", "key": "x", "old": True, "new": False},
            {"time": "kaputt", "key": "y"},
        ],
        CET,
    )
    lines = log.removeprefix(BOM).split("\r\n")
    assert lines[0] == "Zeit;Benutzer;Parameter;Alt;Neu"
    assert lines[1] == "2026-12-05 13:00;;min_run;30;40,5"
    assert lines[2] == "2026-12-05 12:05;Anna;x;ja;nein"
    assert lines[3] == ";;y;;"


def test_json_raw_and_statistics() -> None:
    meta = {"source": "states"}
    out = raw_to_json(meta, [(TEMP, [(T0, "21.5"), (at(5), "unavailable")])], CET)
    assert out["meta"] == meta
    entry = out["series"]["t"]
    assert entry["name"] == "Temperatur"
    assert entry["entity_id"] == "sensor.t"
    assert entry["unit"] == "°C"
    assert entry["points"] == [
        ["2026-12-05T13:00:00+01:00", 21.5],
        ["2026-12-05T13:05:00+01:00", None],
    ]

    stats = statistics_to_json(meta, [(TEMP, [StatRow(T0, mean=1.0, min=0.0, max=2.0)])], UTC)
    assert stats["series"]["t"]["points"] == [
        [
            "2026-12-05T12:00:00+00:00",
            {"mean": 1.0, "min": 0.0, "max": 2.0, "state": None, "sum": None},
        ]
    ]


def test_binary_to_number() -> None:
    assert binary_to_number("on") == 1.0
    assert binary_to_number("OFF") == 0.0
    assert binary_to_number("unavailable") is None
    assert binary_to_number(None) is None


def test_anchor_start_moves_the_start_state_to_the_grid_start() -> None:
    from datetime import UTC, datetime, timedelta

    from custom_components.heat_conductor.core import export as core

    grid_start = datetime(2026, 12, 5, 10, 0, tzinfo=UTC)
    start = grid_start + timedelta(minutes=2)
    later = start + timedelta(minutes=10)
    points = [(start, "heat"), (later, "off")]
    anchored = core.anchor_start(points, start, grid_start)
    assert anchored == [(grid_start, "heat"), (later, "off")]
    grid = core.build_grid(grid_start, grid_start + timedelta(minutes=30), 300)
    assert (
        core.resample(anchored, grid, 300, grid_start + timedelta(minutes=30), False)[0] == "heat"
    )
    assert core.anchor_start(points, grid_start, grid_start) == points
    assert core.anchor_start([(later, "off")], start, grid_start) == [(later, "off")]


def test_daily_rows_take_the_last_state_and_the_mean_of_the_day() -> None:
    from datetime import UTC, datetime

    from custom_components.heat_conductor.core import export as core

    def at(day: int, hour: int) -> datetime:
        return datetime(2026, 12, day, hour, tzinfo=UTC)

    stats = {
        "outdoor_temperature": [
            core.StatRow(at(1, 0), mean=2.0),
            core.StatRow(at(1, 12), mean=6.0),
        ],
        "boiler_starts_today": [
            core.StatRow(at(1, 23), state=5.0),
            core.StatRow(at(1, 1), state=1.0),
            core.StatRow(at(3, 5), state=2.0),
        ],
    }
    days = core.daily_days(at(1, 3), at(3, 20), UTC)
    rows = core.daily_rows(days, stats, UTC)
    assert [row["date"] for row in rows] == ["2026-12-01", "2026-12-02", "2026-12-03"]
    assert rows[0]["outdoor_mean"] == 4.0
    assert rows[0]["releases"] == 5.0
    assert rows[1]["releases"] is None
    assert rows[2]["releases"] == 2.0
    text = core.write_daily_csv(rows)
    assert text.removeprefix("﻿").split("\r\n")[1].startswith("2026-12-01;4;;;;5;")
