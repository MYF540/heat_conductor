"""Data export: resampling and CSV/JSON rendering (pure logic, no Home Assistant imports).

Resampling rules (state history on a fixed time grid)
-----------------------------------------------------
The grid starts at ``start`` and advances by ``interval`` seconds; every grid point ``t``
stands for the bucket ``[t, t + interval)`` and the last bucket ends at or before ``end``.

* Numeric series: the time-weighted mean over the bucket. Time spans without a valid value
  (before the first recorded value, ``unknown``/``unavailable``) do not count; a bucket with
  no valid time at all is empty. A bucket that starts inside a gap but later receives a value
  therefore still yields a mean over the valid part.
* Binary series are converted to 1/0 by the caller (``binary_to_number``) and then
  resampled as numeric, so the cell holds the share of the bucket they were on (0..1).
* Text series: the value that is valid at the start of the bucket (step/hold), so
  ``on``/``off``/enum states are never averaged. Empty before the first recorded value.

``unknown``, ``unavailable``, ``None`` and the empty string are always "no value" (empty cell).

The CSV writers target German Excel by default: ``;`` as delimiter, ``,`` as decimal mark,
UTF-8 with a byte order mark, CRLF line ends, local time without offset, and ``on``/``off``
rendered as ``1``/``0``. Local time labels are derived from absolute instants, so during the
autumn DST change the repeated hour appears twice.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, tzinfo
import io
from typing import Any

BOM = "﻿"
NO_VALUE = frozenset({"unknown", "unavailable", "none", ""})
TIME_FORMAT = "%Y-%m-%d %H:%M"
ALLOWED_INTERVALS = (300, 900, 3600)
STAT_TYPES = ("mean", "min", "max", "state", "sum")

# A recorded history: (time, raw state) sorted by time. The first entry may lie before the
# window start (the state that was valid when the window opened).
Points = list[tuple[datetime, Any]]


@dataclass(frozen=True)
class SeriesInfo:
    """Description of one exported series."""

    key: str
    name: str
    entity_id: str
    unit: str | None
    numeric: bool

    @property
    def header(self) -> str:
        """Column title, ``Name [unit]``."""
        return f"{self.name} [{self.unit}]" if self.unit else self.name


@dataclass(frozen=True)
class ResampledSeries:
    """A series on the common grid."""

    info: SeriesInfo
    values: list[float | str | None]


@dataclass(frozen=True)
class StatRow:
    """One long-term statistics bucket."""

    start: datetime
    mean: float | None = None
    min: float | None = None
    max: float | None = None
    state: float | None = None
    sum: float | None = None


def parse_value(raw: Any, numeric: bool) -> float | str | None:
    """Turn a raw state into a number (numeric) or a string, ``None`` if there is no value."""
    if raw is None:
        return None
    text = str(raw).strip()
    if text.lower() in NO_VALUE:
        return None
    if numeric:
        try:
            value = float(text.replace(",", "."))
        except ValueError:
            return None
        return value if value == value and abs(value) != float("inf") else None
    return text


def binary_to_number(raw: Any) -> float | None:
    """``on`` -> 1.0, ``off`` -> 0.0, anything else -> no value."""
    text = str(raw).strip().lower() if raw is not None else ""
    if text == "on":
        return 1.0
    if text == "off":
        return 0.0
    return None


def floor_to_interval(moment: datetime, interval: int) -> datetime:
    """Round down to a multiple of ``interval`` seconds since the epoch (keeps the timezone)."""
    stamp = int(moment.timestamp())
    return datetime.fromtimestamp(stamp - stamp % interval, moment.tzinfo or UTC)


def build_grid(start: datetime, end: datetime, interval: int) -> list[datetime]:
    """Grid points ``start + n * interval`` whose bucket fits before ``end`` (at least ``start``
    bucket is included if ``start < end``)."""
    if interval <= 0:
        raise ValueError("interval must be positive")
    grid: list[datetime] = []
    step = timedelta(seconds=interval)
    moment = start
    while moment < end:
        grid.append(moment)
        moment += step
    return grid


def resample(
    points: Points, grid: list[datetime], interval: int, end: datetime, numeric: bool
) -> list[float | str | None]:
    """Resample a state history onto ``grid`` (see the module docstring for the rules)."""
    parsed = sorted(
        ((moment.timestamp(), parse_value(raw, numeric)) for moment, raw in points),
        key=lambda item: item[0],
    )
    times = [item[0] for item in parsed]
    end_ts = end.timestamp()
    result: list[float | str | None] = []
    index = 0  # last change at or before the current bucket start
    for point in grid:
        bucket_start = point.timestamp()
        bucket_end = min(bucket_start + interval, end_ts)
        while index < len(times) and times[index] <= bucket_start:
            index += 1
        current = index - 1  # state valid at bucket start, -1 if none yet
        if not numeric:
            result.append(parsed[current][1] if current >= 0 else None)
            continue
        weighted = 0.0
        valid = 0.0
        cursor = bucket_start
        value = parsed[current][1] if current >= 0 else None
        follow = index
        while cursor < bucket_end:
            until = min(times[follow], bucket_end) if follow < len(times) else bucket_end
            if value is not None and until > cursor:
                weighted += float(value) * (until - cursor)
                valid += until - cursor
            cursor = until
            if follow < len(times) and times[follow] <= cursor:
                value = parsed[follow][1]
                follow += 1
        result.append(weighted / valid if valid > 0 else None)
    return result


def anchor_start(points: Points, start: datetime, grid_start: datetime) -> Points:
    """Make the state valid at ``start`` count from the first bucket start.

    The grid begins at ``start`` rounded down, so a state recorded at ``start`` would
    otherwise be missing in the first bucket (text series would start empty).
    """
    if grid_start >= start:
        return points
    before = [item for item in points if item[0] <= start]
    if not before:
        return points
    last = max(before, key=lambda item: item[0])
    return [(grid_start, last[1])] + [item for item in points if item[0] > start]


def format_number(value: float, decimal: str = ",") -> str:
    """Plain decimal text without exponent and trailing zeros."""
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    if text in ("", "-0"):
        text = "0"
    return text.replace(".", decimal)


def format_cell(value: Any, decimal: str = ",") -> str:
    """Render one CSV cell; ``on``/``off`` become ``1``/``0``, empty values stay empty."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return format_number(float(value), decimal)
    text = str(value)
    lowered = text.lower()
    if lowered == "on":
        return "1"
    if lowered == "off":
        return "0"
    return text


def format_time(moment: datetime, tz: tzinfo) -> str:
    """Local time label, e.g. ``2026-12-05 14:15``."""
    return moment.astimezone(tz).strftime(TIME_FORMAT)


def _render(rows: list[list[str]], delimiter: str) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=delimiter, lineterminator="\r\n")
    writer.writerows(rows)
    return BOM + buffer.getvalue()


def write_wide_csv(
    grid: list[datetime],
    series: list[ResampledSeries],
    tz: tzinfo,
    delimiter: str = ";",
    decimal: str = ",",
) -> str:
    """One row per grid point, one column per series (BOM included)."""
    rows = [["Zeit", *(s.info.header for s in series)]]
    for position, moment in enumerate(grid):
        rows.append(
            [
                format_time(moment, tz),
                *(format_cell(s.values[position], decimal) for s in series),
            ]
        )
    return _render(rows, delimiter)


def stat_columns(rows: list[StatRow]) -> list[str]:
    """Statistic types that have at least one value (mean/min/max always)."""
    present = ["mean", "min", "max"]
    for kind in ("state", "sum"):
        if any(getattr(row, kind) is not None for row in rows):
            present.append(kind)
    return present


_STAT_LABEL = {
    "mean": "Mittel",
    "min": "Min",
    "max": "Max",
    "state": "Stand",
    "sum": "Summe",
}


def write_statistics_csv(
    data: list[tuple[SeriesInfo, list[StatRow]]],
    tz: tzinfo,
    delimiter: str = ";",
    decimal: str = ",",
) -> str:
    """Hourly long-term statistics: per series Mean/Min/Max (plus State/Sum when present)."""
    columns = [(info, stat_columns(rows)) for info, rows in data]
    header = ["Zeit"]
    for info, kinds in columns:
        label = f"{info.name} [{info.unit}]" if info.unit else info.name
        header.extend(f"{label} {_STAT_LABEL[kind]}" for kind in kinds)
    lookup = [{row.start.timestamp(): row for row in rows} for _, rows in data]
    stamps = sorted({stamp for table in lookup for stamp in table})
    out = [header]
    for stamp in stamps:
        line = [format_time(datetime.fromtimestamp(stamp, UTC), tz)]
        for table, (_, kinds) in zip(lookup, columns, strict=True):
            row = table.get(stamp)
            line.extend(format_cell(getattr(row, kind) if row else None, decimal) for kind in kinds)
        out.append(line)
    return _render(out, delimiter)


def write_learning_csv(rows: list[dict[str, Any]], delimiter: str = ";", decimal: str = ",") -> str:
    """Learning history, one row per room and day.

    Each row needs ``room``, ``day``, ``heat_rate`` and ``cooling_tau``.
    """
    out = [["Raum", "Tag", "Aufheizrate [K/h]", "Auskühl-Zeitkonstante [h]"]]
    for row in rows:
        out.append(
            [
                str(row.get("room", "")),
                str(row.get("day", "")),
                format_cell(row.get("heat_rate"), decimal),
                format_cell(row.get("cooling_tau"), decimal),
            ]
        )
    return _render(out, delimiter)


def _changelog_value(value: Any, decimal: str) -> str:
    if isinstance(value, bool):
        return "ja" if value else "nein"
    return format_cell(value, decimal)


def write_changelog_csv(
    entries: list[dict[str, Any]], tz: tzinfo, delimiter: str = ";", decimal: str = ","
) -> str:
    """Parameter change log (entries as stored: time, user, key, old, new)."""
    out = [["Zeit", "Benutzer", "Parameter", "Alt", "Neu"]]
    for entry in entries:
        raw = entry.get("time")
        try:
            moment = datetime.fromisoformat(raw) if raw else None
        except TypeError, ValueError:
            moment = None
        if moment is not None and moment.tzinfo is None:
            moment = moment.replace(tzinfo=tz)
        out.append(
            [
                format_time(moment, tz) if moment else "",
                str(entry.get("user") or ""),
                str(entry.get("key", "")),
                _changelog_value(entry.get("old"), decimal),
                _changelog_value(entry.get("new"), decimal),
            ]
        )
    return _render(out, delimiter)


def _series_json(info: SeriesInfo, points: list[Any]) -> dict[str, Any]:
    return {
        "name": info.name,
        "entity_id": info.entity_id,
        "unit": info.unit,
        "points": points,
    }


def raw_to_json(
    meta: dict[str, Any], data: list[tuple[SeriesInfo, Points]], tz: tzinfo
) -> dict[str, Any]:
    """Raw state changes: ``points`` are ``[iso time, value]``; no value is ``null``."""
    series: dict[str, Any] = {}
    for info, points in data:
        series[info.key] = _series_json(
            info,
            [
                [moment.astimezone(tz).isoformat(), parse_value(raw, info.numeric)]
                for moment, raw in points
            ],
        )
    return {"meta": meta, "series": series}


def statistics_to_json(
    meta: dict[str, Any], data: list[tuple[SeriesInfo, list[StatRow]]], tz: tzinfo
) -> dict[str, Any]:
    """Hourly statistics: ``points`` are ``[iso time, {mean, min, max, state, sum}]``."""
    series: dict[str, Any] = {}
    for info, rows in data:
        series[info.key] = _series_json(
            info,
            [
                [
                    row.start.astimezone(tz).isoformat(),
                    {kind: getattr(row, kind) for kind in STAT_TYPES},
                ]
                for row in rows
            ],
        )
    return {"meta": meta, "series": series}


# Daily table: (JSON key, sensor key, how a day is condensed, CSV header).
# "mean": mean of the hourly means; "state": last hourly state of the day (counters that
# reset at midnight); "last_mean": last hourly mean of the day.
DAILY_COLUMNS = (
    ("outdoor_mean", "outdoor_temperature", "mean", "Außentemperatur Mittel [°C]"),
    ("gas_kwh", "gas_energy_today", "state", "Gas [kWh]"),
    ("burner_starts", "burner_starts_today", "state", "Brennerstarts"),
    ("burner_runtime_min", "burner_runtime_today", "state", "Brennerlaufzeit [min]"),
    ("releases", "boiler_starts_today", "state", "Freigaben"),
    ("release_minutes", "boiler_runtime_today", "state", "Freigabedauer [min]"),
    ("longest_release_min", "longest_release_today", "state", "Längste Freigabe [min]"),
    (
        "max_burner_starts_per_release",
        "max_release_burner_starts_today",
        "state",
        "Brennerstarts je Freigabe (max)",
    ),
    ("condensing_share", "condensing_share_today", "last_mean", "Brennwertanteil [%]"),
)


def daily_days(start: datetime, end: datetime, tz: tzinfo) -> list[date]:
    """Local calendar days from ``start`` to ``end`` (both inclusive)."""
    first = start.astimezone(tz).date()
    last = end.astimezone(tz).date()
    return [first + timedelta(days=n) for n in range((last - first).days + 1)]


def daily_rows(
    days: list[date], stats: dict[str, list[StatRow]], tz: tzinfo
) -> list[dict[str, Any]]:
    """One row per day from hourly statistics keyed by sensor key (missing = ``None``)."""
    rows = []
    for day in days:
        row: dict[str, Any] = {"date": day.isoformat()}
        for key, sensor, kind, _ in DAILY_COLUMNS:
            of_day = sorted(
                (r for r in stats.get(sensor, []) if r.start.astimezone(tz).date() == day),
                key=lambda r: r.start,
            )
            value: float | None = None
            if kind == "mean":
                means = [r.mean for r in of_day if r.mean is not None]
                value = sum(means) / len(means) if means else None
            else:
                attr = "state" if kind == "state" else "mean"
                values = [getattr(r, attr) for r in of_day if getattr(r, attr) is not None]
                value = values[-1] if values else None
            row[key] = value
        rows.append(row)
    return rows


def write_daily_csv(rows: list[dict[str, Any]], delimiter: str = ";", decimal: str = ",") -> str:
    """Daily table, one row per local day."""
    out = [["Datum", *(header for *_, header in DAILY_COLUMNS)]]
    for row in rows:
        out.append(
            [str(row["date"]), *(format_cell(row.get(key), decimal) for key, *_ in DAILY_COLUMNS)]
        )
    return _render(out, delimiter)
