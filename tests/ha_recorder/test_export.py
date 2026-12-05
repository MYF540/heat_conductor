"""Export endpoint with a running recorder."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.recorder import Recorder, get_instance
from homeassistant.components.recorder.models import StatisticMeanType
from homeassistant.components.recorder.statistics import async_import_statistics
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, MockUser
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)
from pytest_homeassistant_custom_component.typing import ClientSessionGenerator

from custom_components.heat_conductor.export import async_register_export_view
from custom_components.heat_conductor.params import PARAMS
from tests.ha.conftest import OUTDOOR, set_inputs

URL = "/api/heat_conductor/export"


async def _client(hass: HomeAssistant, hass_client: ClientSessionGenerator, *token: str) -> Any:
    """Authenticated client (the HTTP server is not part of the default test hass)."""
    assert await async_setup_component(hass, "http", {})
    # Register the view before the test client starts: the client freezes the router,
    # unlike Home Assistant itself, which allows late registration.
    async_register_export_view(hass)
    return await hass_client(*token)


def _iso(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat()


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    set_inputs(hass)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _lines(text: str) -> list[str]:
    assert text.startswith("﻿")
    return text.removeprefix("﻿").split("\r\n")


def _floor5(moment: datetime) -> datetime:
    return moment.replace(minute=moment.minute - moment.minute % 5, second=0, microsecond=0)


async def _record_outdoor(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory
) -> tuple[datetime, datetime]:
    """Outdoor 3 degrees from now, 5 degrees 10 minutes later; returns (start, end).

    Time only moves forward (the access token must stay valid): 20 minutes in total.
    """
    t0 = dt_util.utcnow()
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=10))
    hass.states.async_set(OUTDOOR, "5.0", {"unit_of_measurement": "°C"})
    await hass.async_block_till_done()
    freezer.tick(timedelta(minutes=10))
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    return _floor5(t0) - timedelta(minutes=10), dt_util.utcnow()


async def test_states_csv(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
    freezer: FrozenDateTimeFactory,
) -> None:
    client = await _client(hass, hass_client)
    await _setup(hass, entry)
    start, end = await _record_outdoor(hass, freezer)

    response = await client.get(
        URL,
        params={
            "start": _iso(start),
            "end": _iso(end),
            "series": "outdoor_temperature,heat_request",
            "interval": "300",
        },
    )
    assert response.status == 200
    assert response.headers["Content-Type"].startswith("text/csv")
    disposition = response.headers["Content-Disposition"]
    assert disposition.startswith('attachment; filename="heatconductor_series_')
    assert disposition.endswith('.csv"')
    lines = _lines(await response.text())
    assert lines[0] == "Zeit;Außentemperatur [°C];Wärmeanforderung [Anteil an]"
    rows = [line.split(";") for line in lines[1:] if line]
    assert 6 <= len(rows) <= 7
    assert rows[0][0] == dt_util.as_local(start).strftime("%Y-%m-%d %H:%M")
    assert rows[0][1] == ""  # nothing recorded before the test started
    assert rows[3][1] == "3"
    assert rows[-1][1] == "5"
    assert 0 <= float(rows[-1][2].replace(",", ".")) <= 1  # share of time on


async def test_states_json_and_separators(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
    freezer: FrozenDateTimeFactory,
) -> None:
    client = await _client(hass, hass_client)
    await _setup(hass, entry)
    start, end = await _record_outdoor(hass, freezer)
    params = {
        "start": _iso(start),
        "end": _iso(end),
        "series": "outdoor_temperature",
        "source": "states",
    }
    response = await client.get(URL, params={**params, "format": "json"})
    assert response.status == 200
    assert response.headers["Content-Type"].startswith("application/json")
    assert response.headers["Content-Disposition"].endswith('.json"')
    body = await response.json()
    assert body["meta"]["source"] == "states"
    assert body["meta"]["interval"] == 900
    series = body["series"]["outdoor_temperature"]
    assert series["unit"] == "°C"
    values = [value for _, value in series["points"]]
    assert 3.0 in values
    assert 5.0 in values

    csv = await client.get(
        URL, params={**params, "delimiter": ",", "decimal": ".", "interval": "3600"}
    )
    assert csv.status == 200
    assert _lines(await csv.text())[0] == "Zeit,Außentemperatur [°C]"


async def test_statistics_source_auto_and_explicit(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
) -> None:
    client = await _client(hass, hass_client)
    await _setup(hass, entry)
    total = next(e for e in hass.states.async_entity_ids("sensor") if "total_demand" in e)
    start = (dt_util.utcnow() - timedelta(days=20)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    async_import_statistics(
        hass,
        {
            "source": "recorder",
            "statistic_id": total,
            "name": None,
            "has_sum": False,
            "mean_type": StatisticMeanType.ARITHMETIC,
            "unit_class": None,
            "unit_of_measurement": "%",
        },
        [
            {"start": start, "mean": 40.0, "min": 30.0, "max": 55.5},
            {"start": start + timedelta(hours=1), "mean": 50.0, "min": 45.0, "max": 60.0},
        ],
    )
    await async_wait_recording_done(hass)
    get_instance(hass).keep_days = 2  # the window is older than the raw retention

    params = {
        "start": _iso(start),
        "end": _iso(start + timedelta(days=1)),
        "series": "total_demand,heat_request",
    }
    response = await client.get(URL, params=params)  # auto -> statistics
    assert response.status == 200
    lines = _lines(await response.text())
    assert lines[0] == "Zeit;Gesamtbedarf [%] Mittel;Gesamtbedarf [%] Min;Gesamtbedarf [%] Max"
    rows = [line.split(";") for line in lines[1:] if line]
    assert [row[1:] for row in rows] == [["40", "30", "55,5"], ["50", "45", "60"]]

    as_json = await client.get(URL, params={**params, "format": "json"})
    body = await as_json.json()
    assert body["meta"]["source"] == "statistics"
    assert body["meta"]["interval"] == 3600
    assert list(body["series"]) == ["total_demand"]  # binary sensors have no statistics
    assert body["series"]["total_demand"]["points"][0][1]["max"] == 55.5

    only_binary = await client.get(URL, params={**params, "series": "heat_request"})
    assert only_binary.status == 400


async def test_validation_errors(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
) -> None:
    client = await _client(hass, hass_client)
    await _setup(hass, entry)
    now = dt_util.utcnow()
    ok = {"start": _iso(now - timedelta(hours=5)), "end": _iso(now - timedelta(hours=1))}

    async def status(**extra: str) -> int:
        return (await client.get(URL, params={**ok, **extra})).status

    assert await status() == 200
    assert (await client.get(URL)).status == 400  # start missing
    assert (await client.get(URL, params={"start": "gestern", "end": ok["end"]})).status == 400
    assert await status(start=_iso(now - timedelta(hours=1)), end=ok["start"]) == 400
    assert await status(interval="60") == 400
    assert await status(interval="abc") == 400
    assert await status(source="magic") == 400
    assert await status(dataset="foo") == 400
    assert await status(format="xlsx") == 400
    assert await status(series="gibt_es_nicht") == 400
    assert await status(delimiter="x") == 400
    assert await status(delimiter=";", decimal=";") == 400
    too_long = {"start": _iso(now - timedelta(days=40)), "source": "states"}
    assert await status(**too_long) == 400
    message = await (await client.get(URL, params={**ok, **too_long})).json()
    assert "31" in message["message"]
    too_long_stats = {"start": _iso(now - timedelta(days=400)), "source": "statistics"}
    assert await status(**too_long_stats) == 400


async def test_learning_and_changelog(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
) -> None:
    client = await _client(hass, hass_client)
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    room = next(r for r in coordinator.rooms if r.name == "Bad")
    coordinator.engine.learner.room(room.room_id).history.extend(
        [
            {"day": "2026-12-03", "heat_rate": 1.25, "cooling_tau": None},
            {"day": "2026-12-04", "heat_rate": 1.5, "cooling_tau": 30.5},
        ]
    )
    coordinator.changelog.append(
        {
            "time": "2026-12-05T12:00:00+00:00",
            "user": "Anna",
            "key": "min_run",
            "old": 30,
            "new": 40,
        }
    )

    learning = await client.get(URL, params={"dataset": "learning"})
    assert learning.status == 200
    lines = _lines(await learning.text())
    assert lines[1] == "Bad;2026-12-03;1,25;"
    assert lines[2] == "Bad;2026-12-04;1,5;30,5"
    assert "heatconductor_learning_" in learning.headers["Content-Disposition"]

    as_json = await (await client.get(URL, params={"dataset": "learning", "format": "json"})).json()
    assert [row["day"] for row in as_json["rows"]] == ["2026-12-03", "2026-12-04"]
    assert as_json["rows"][0]["room"] == "Bad"

    changelog = await client.get(URL, params={"dataset": "changelog"})
    assert changelog.status == 200
    lines = _lines(await changelog.text())
    assert lines[0] == "Zeit;Benutzer;Parameter;Alt;Neu"
    assert lines[1].endswith(";Anna;min_run;30;40")
    as_json = await (
        await client.get(URL, params={"dataset": "changelog", "format": "json"})
    ).json()
    assert as_json["entries"][0]["key"] == "min_run"


async def test_non_admin_forbidden_and_not_loaded(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
    hass_read_only_user: MockUser,
    hass_read_only_access_token: str,
) -> None:
    reader = await _client(hass, hass_client, hass_read_only_access_token)
    admin = await _client(hass, hass_client)
    # Integration not loaded yet.
    from custom_components.heat_conductor import async_setup

    await async_setup(hass, {})
    assert (await admin.get(URL, params={"dataset": "changelog"})).status == 503

    await _setup(hass, entry)
    assert (await reader.get(URL, params={"dataset": "changelog"})).status == 403
    assert (await admin.get(URL, params={"dataset": "changelog"})).status == 200


def _entity(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> str:
    from homeassistant.helpers import entity_registry as er

    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", "heat_conductor", f"{entry.entry_id}_{key}"
    )
    assert entity_id is not None, key
    return entity_id


def _import(
    hass: HomeAssistant,
    entity_id: str,
    rows: list[dict[str, Any]],
    unit: str,
    has_sum: bool = False,
) -> None:
    async_import_statistics(
        hass,
        {
            "source": "recorder",
            "statistic_id": entity_id,
            "name": None,
            "has_sum": has_sum,
            "mean_type": StatisticMeanType.ARITHMETIC,
            "unit_class": None,
            "unit_of_measurement": unit,
        },
        rows,
    )


async def test_unchanged_entities_get_their_current_state_as_start_value(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The recorder purged the old state row: the current state stands in for it."""
    client = await _client(hass, hass_client)
    await _setup(hass, entry)
    freezer.tick(timedelta(minutes=12))
    await hass.async_block_till_done()
    end = dt_util.utcnow()
    start = end - timedelta(minutes=7, seconds=30)  # not on the 5 minute grid
    demand = hass.states.get(_entity(hass, entry, "total_demand"))
    assert demand.last_changed < start

    with patch("custom_components.heat_conductor.export._query_states", return_value={}):
        response = await client.get(
            URL,
            params={
                "start": _iso(start),
                "end": _iso(end),
                "series": "total_demand,boiler_state",
                "interval": "300",
            },
        )
    assert response.status == 200
    rows = [line.split(";") for line in _lines(await response.text())[1:] if line]
    assert len(rows) >= 2
    boiler = hass.states.get(_entity(hass, entry, "boiler_state")).state
    assert {row[1] for row in rows} == {
        str(float(demand.state)).replace(".", ",").removesuffix(",0")
    }
    assert {row[2] for row in rows} == {boiler}  # also the first row (text column)


async def test_start_value_falls_back_to_the_last_statistics_mean(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The entity changed since the window start and its old row is gone."""
    client = await _client(hass, hass_client)
    await _setup(hass, entry)
    entity_id = _entity(hass, entry, "total_demand")
    end = dt_util.utcnow() + timedelta(minutes=15)
    freezer.tick(timedelta(minutes=15))
    start = (end - timedelta(hours=1)).replace(minute=0, second=0, microsecond=0) + timedelta(
        minutes=5
    )
    before = start.replace(minute=0)
    _import(
        hass,
        entity_id,
        [
            {"start": before - timedelta(hours=2), "mean": 11.0, "min": 10.0, "max": 12.0},
            {"start": before, "mean": 42.0, "min": 40.0, "max": 44.0},
        ],
        "%",
    )
    await async_wait_recording_done(hass)

    with patch("custom_components.heat_conductor.export._query_states", return_value={}):
        response = await client.get(
            URL,
            params={
                "start": _iso(start),
                "end": _iso(end),
                "series": "total_demand",
                "source": "states",
                "interval": "300",
            },
        )
    assert response.status == 200
    rows = [line.split(";") for line in _lines(await response.text())[1:] if line]
    assert rows
    assert {row[1] for row in rows} == {"42"}


async def test_json_meta_has_version_and_parameters(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
) -> None:
    client = await _client(hass, hass_client)
    await _setup(hass, entry)
    now = dt_util.utcnow()
    window = {"start": _iso(now - timedelta(hours=2)), "end": _iso(now - timedelta(hours=1))}
    first = PARAMS[0]
    for dataset, extra in (
        ("series", {"series": "total_demand"}),
        ("learning", {}),
        ("changelog", {}),
        ("daily", {}),
    ):
        response = await client.get(
            URL, params={"dataset": dataset, "format": "json", **window, **extra}
        )
        assert response.status == 200, dataset
        meta = (await response.json())["meta"]
        assert meta["dataset"] == dataset
        assert meta["version"] == "0.15.0"
        assert meta["params"][first.key] == entry.options.get(first.key, first.default)
        assert set(meta["params"]) == {meta.key for meta in PARAMS}
    csv = await client.get(URL, params={"dataset": "changelog"})
    assert "version" not in (await csv.text())  # CSV stays a plain table


async def test_daily_dataset(
    recorder_mock: Recorder,
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_client: ClientSessionGenerator,
) -> None:
    client = await _client(hass, hass_client)
    await _setup(hass, entry)
    tz = dt_util.get_default_time_zone()
    today = dt_util.now().date()
    days = [today - timedelta(days=3), today - timedelta(days=2)]

    def hour(day: Any, h: int) -> datetime:
        from datetime import time

        return datetime.combine(day, time(h), tz).astimezone(UTC)

    _import(
        hass,
        _entity(hass, entry, "outdoor_temperature"),
        [{"start": hour(d, h), "mean": m} for d in days for h, m in ((0, 2.0), (12, 6.0))],
        "°C",
    )
    for key, unit, values in (
        ("boiler_starts_today", "", (1, 4)),
        ("boiler_runtime_today", "min", (30, 700)),
        ("longest_release_today", "min", (30, 480)),
        ("max_release_burner_starts_today", "", (1, 3)),
    ):
        _import(
            hass,
            _entity(hass, entry, key),
            [
                {"start": hour(d, h), "state": v, "sum": v}
                for d in days
                for h, v in ((0, values[0]), (23, values[1]))
            ],
            unit,
            has_sum=True,
        )
    await async_wait_recording_done(hass)

    params = {
        "dataset": "daily",
        "start": _iso(hour(days[0], 0)),
        "end": _iso(hour(days[1], 23) + timedelta(minutes=30)),
    }
    response = await client.get(URL, params=params)
    assert response.status == 200
    assert "heatconductor_daily_" in response.headers["Content-Disposition"]
    lines = _lines(await response.text())
    assert lines[0] == (
        "Datum;Außentemperatur Mittel [°C];Gas [kWh];Brennerstarts;Brennerlaufzeit [min];"
        "Freigaben;Freigabedauer [min];Längste Freigabe [min];"
        "Brennerstarts je Freigabe (max);Brennwertanteil [%]"
    )
    rows = [line.split(";") for line in lines[1:] if line]
    assert [row[0] for row in rows] == [d.isoformat() for d in days]
    # outdoor mean, no gas/burner sensors, then the last state of each day
    assert rows[0][1:] == ["4", "", "", "", "4", "700", "480", "3", ""]

    as_json = await (await client.get(URL, params={**params, "format": "json"})).json()
    assert as_json["rows"][1]["releases"] == 4
    assert as_json["rows"][1]["gas_kwh"] is None
    assert as_json["rows"][1]["longest_release_min"] == 480
    assert as_json["meta"]["dataset"] == "daily"

    bad = await client.get(
        URL, params={"dataset": "daily", "start": params["end"], "end": params["start"]}
    )
    assert bad.status == 400
