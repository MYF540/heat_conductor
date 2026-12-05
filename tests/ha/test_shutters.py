"""Shutter control inside Home Assistant: room settings, entities, cover services, forecast."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.heat_conductor.const import (
    CONF_BOILER_SWITCH,
    CONF_COVERS,
    CONF_FACADE_AZIMUTH,
    CONF_OUTDOOR_SENSORS,
    CONF_ROOM_KIND,
    CONF_WEIGHT,
    DOMAIN,
    PARAMETER_DEFAULTS,
    SUBENTRY_ROOM,
)
from custom_components.heat_conductor.helpers import async_fetch_forecast

from .conftest import OUTDOOR, set_inputs

COVER_POS = "cover.wohnzimmer_rollladen"
COVER_SIMPLE = "cover.wohnzimmer_markise"
SET_POSITION = 4  # CoverEntityFeature.SET_POSITION
# 14:00 local time of the test time zone (US/Pacific): daytime, outside the quiet period
DAYTIME = "2026-01-15 22:00:00+00:00"


@pytest.fixture
def shutter_entry() -> MockConfigEntry:
    """A config entry with one room that has two covers and a facade azimuth."""
    from homeassistant.config_entries import ConfigSubentryData

    return MockConfigEntry(
        domain=DOMAIN,
        title="HeatConductor",
        data={},
        options={
            **PARAMETER_DEFAULTS,
            CONF_OUTDOOR_SENSORS: [OUTDOOR],
            CONF_BOILER_SWITCH: "switch.kessel",
        },
        unique_id=DOMAIN,
        subentries_data=[
            ConfigSubentryData(
                data={
                    CONF_ROOM_KIND: "monitor",
                    "room_temperature": "sensor.schlafzimmer_temperatur",
                    CONF_COVERS: [COVER_POS, COVER_SIMPLE],
                    CONF_FACADE_AZIMUTH: 180,
                    CONF_WEIGHT: 1.0,
                },
                subentry_type=SUBENTRY_ROOM,
                title="Wohnzimmer",
                unique_id=None,
            ),
        ],
    )


def _set_covers(hass: HomeAssistant) -> None:
    hass.states.async_set(
        COVER_POS, "open", {"current_position": 100, "supported_features": SET_POSITION}
    )
    hass.states.async_set(COVER_SIMPLE, "open", {"supported_features": 3})  # open, close only


def _entity_id(hass: HomeAssistant, platform: str, unique_id: str) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(platform, DOMAIN, unique_id)
    assert entity_id is not None, unique_id
    return entity_id


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return next(iter(entry.subentries))


async def test_room_subentry_with_covers_and_facade(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    set_inputs(hass)
    await _setup(hass, entry)

    result = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_ROOM), context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"],
        {
            CONF_NAME: "Wohnzimmer",
            CONF_ROOM_KIND: "monitor",
            "room_temperature": "sensor.schlafzimmer_temperatur",
            CONF_COVERS: [COVER_POS],
            CONF_FACADE_AZIMUTH: 0,
            CONF_WEIGHT: 1.0,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_COVERS] == [COVER_POS]
    assert result["data"][CONF_FACADE_AZIMUTH] == 0  # north is a valid direction


async def test_entities_exist_only_for_rooms_with_covers(
    hass: HomeAssistant, shutter_entry: MockConfigEntry
) -> None:
    set_inputs(hass)
    _set_covers(hass)
    room_id = await _setup(hass, shutter_entry)

    assert hass.states.get(_entity_id(hass, "switch", f"{shutter_entry.entry_id}_shutter_control"))
    for platform, key in (
        ("switch", "shutter_automation"),
        ("switch", "shutter_use_sun"),
        ("number", "shutter_close_temperature"),
        ("number", "shutter_open_temperature"),
        ("number", "shutter_close_position"),
        ("time", "shutter_evening"),
        ("time", "shutter_morning"),
        ("sensor", "shutter"),
    ):
        assert hass.states.get(_entity_id(hass, platform, f"{room_id}_{key}")) is not None

    evening = hass.states.get(_entity_id(hass, "time", f"{room_id}_shutter_evening"))
    assert evening.state == "20:00:00"
    close_temp = hass.states.get(_entity_id(hass, "number", f"{room_id}_shutter_close_temperature"))
    assert float(close_temp.state) == 0.0
    assert (
        hass.states.get(_entity_id(hass, "switch", f"{room_id}_shutter_automation")).state == "on"
    )


async def test_rooms_without_covers_have_no_shutter_entities(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    set_inputs(hass)
    await _setup(hass, entry)

    unique_ids = {e.unique_id for e in er.async_get(hass).entities.values()}
    assert f"{entry.entry_id}_shutter_control" in unique_ids  # the master switch always exists
    assert not [
        u for u in unique_ids if "shutter" in u and u != f"{entry.entry_id}_shutter_control"
    ]


async def test_room_settings_can_be_changed(
    hass: HomeAssistant, shutter_entry: MockConfigEntry
) -> None:
    set_inputs(hass)
    _set_covers(hass)
    room_id = await _setup(hass, shutter_entry)

    evening = _entity_id(hass, "time", f"{room_id}_shutter_evening")
    await hass.services.async_call(
        "time", "set_value", {"entity_id": evening, "time": "21:30:00"}, blocking=True
    )
    number = _entity_id(hass, "number", f"{room_id}_shutter_close_position")
    await hass.services.async_call(
        "number", "set_value", {"entity_id": number, "value": 10}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)

    runtime = shutter_entry.runtime_data.engine.shutter_runtime(room_id)
    assert runtime.evening == 21 * 60 + 30
    assert runtime.close_position == 10.0
    assert hass.states.get(evening).state == "21:30:00"


async def test_master_switch_off_sends_no_cover_commands(
    hass: HomeAssistant, shutter_entry: MockConfigEntry, freezer: Any
) -> None:
    freezer.move_to(DAYTIME)
    set_inputs(hass, outdoor=-5.0)
    _set_covers(hass)
    room_id = await _setup(hass, shutter_entry)
    set_position = async_mock_service(hass, "cover", "set_cover_position")
    close = async_mock_service(hass, "cover", "close_cover")

    master = _entity_id(hass, "switch", f"{shutter_entry.entry_id}_shutter_control")
    assert hass.states.get(master).state == "off"
    await shutter_entry.runtime_data.async_refresh()
    await hass.async_block_till_done(wait_background_tasks=True)

    assert set_position == [] and close == []
    # The decision is still shown, as planned.
    sensor = hass.states.get(_entity_id(hass, "sensor", f"{room_id}_shutter"))
    assert sensor.state == "closed"
    assert sensor.attributes["reason"] == "frost"
    assert sensor.attributes["control_active"] is False


async def test_frost_closes_covers_with_matching_service(
    hass: HomeAssistant, shutter_entry: MockConfigEntry, freezer: Any
) -> None:
    freezer.move_to(DAYTIME)
    set_inputs(hass, outdoor=-5.0)
    _set_covers(hass)
    room_id = await _setup(hass, shutter_entry)
    set_position = async_mock_service(hass, "cover", "set_cover_position")
    close = async_mock_service(hass, "cover", "close_cover")
    opened = async_mock_service(hass, "cover", "open_cover")

    master = _entity_id(hass, "switch", f"{shutter_entry.entry_id}_shutter_control")
    await hass.services.async_call("switch", "turn_on", {"entity_id": master}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)

    assert shutter_entry.runtime_data.settings.shutter_control_enabled is True
    assert [c.data["entity_id"] for c in set_position] == [COVER_POS]
    assert set_position[0].data["position"] == 0
    assert [c.data["entity_id"] for c in close] == [COVER_SIMPLE]  # no SET_POSITION support
    assert opened == []

    sensor = hass.states.get(_entity_id(hass, "sensor", f"{room_id}_shutter"))
    assert sensor.state == "closed"
    assert sensor.attributes["control_active"] is True
    covers = {c["entity_id"]: c for c in sensor.attributes["covers"]}
    assert covers[COVER_POS]["closed_by_us"] is True
    assert covers[COVER_POS]["saved_position"] == 100


async def test_close_position_is_used_for_set_position(
    hass: HomeAssistant, shutter_entry: MockConfigEntry, freezer: Any
) -> None:
    freezer.move_to(DAYTIME)
    set_inputs(hass, outdoor=-5.0)
    _set_covers(hass)
    room_id = await _setup(hass, shutter_entry)
    set_position = async_mock_service(hass, "cover", "set_cover_position")
    async_mock_service(hass, "cover", "close_cover")

    number = _entity_id(hass, "number", f"{room_id}_shutter_close_position")
    await hass.services.async_call(
        "number", "set_value", {"entity_id": number, "value": 10}, blocking=True
    )
    master = _entity_id(hass, "switch", f"{shutter_entry.entry_id}_shutter_control")
    await hass.services.async_call("switch", "turn_on", {"entity_id": master}, blocking=True)
    await hass.async_block_till_done(wait_background_tasks=True)

    assert [c.data["position"] for c in set_position] == [10]


async def test_forecast_points_with_wind_in_kmh(hass: HomeAssistant) -> None:
    weather = "weather.home"
    hass.states.async_set(weather, "sunny", {"wind_speed_unit": "m/s"})

    async def get_forecasts(call: ServiceCall) -> dict[str, Any]:
        return {
            weather: {
                "forecast": [
                    {
                        "datetime": "2026-01-15T23:00:00+00:00",
                        "temperature": -2.0,
                        "wind_speed": 10,
                    },
                    {"datetime": "2026-01-16T00:00:00+00:00", "temperature": -4.0},
                    {"datetime": "broken", "temperature": 1.0},
                ]
            }
        }

    hass.services.async_register(
        "weather", "get_forecasts", get_forecasts, supports_response=SupportsResponse.ONLY
    )
    now = datetime.fromisoformat("2026-01-15T22:00:00+00:00")
    forecast_6h, forecast_12h, points = await async_fetch_forecast(hass, weather, now)

    assert forecast_6h == pytest.approx(-3.0)
    assert forecast_12h == pytest.approx(-3.0)
    assert len(points) == 2
    assert points[0].temperature == -2.0
    assert points[0].wind_speed == pytest.approx(36.0)  # 10 m/s
    assert points[0].when.utcoffset() is not None
    assert points[1].wind_speed is None


async def test_diagnostics_and_websocket_contain_shutters(
    hass: HomeAssistant, shutter_entry: MockConfigEntry, freezer: Any
) -> None:
    from custom_components.heat_conductor.websocket_api import build_state

    freezer.move_to(DAYTIME)
    set_inputs(hass, outdoor=-5.0)
    _set_covers(hass)
    await _setup(hass, shutter_entry)

    state = build_state(hass, shutter_entry.runtime_data)
    room = state["rooms"][0]
    assert room["covers"] == 2
    assert room["shutter"]["wish"] == "closed"
    assert room["shutter"]["reason"] == "frost"
    assert len(room["shutter"]["covers"]) == 2


async def test_options_flow_shutters_step(
    hass: HomeAssistant, shutter_entry: MockConfigEntry
) -> None:
    from custom_components.heat_conductor.const import (
        CONF_SHUTTER_CLOSE_TEMP,
        CONF_SHUTTER_EVENING,
        CONF_SHUTTER_MORNING,
        CONF_SHUTTER_SUN_MIN_RATIO,
    )
    from custom_components.heat_conductor.params import GROUPS, shutter_params

    assert "shutters" in GROUPS
    defaults = shutter_params({})
    assert (defaults.default_evening, defaults.default_morning) == (20 * 60, 7 * 60)

    set_inputs(hass)
    _set_covers(hass)
    await _setup(hass, shutter_entry)
    result = await hass.config_entries.options.async_init(shutter_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "shutters"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "shutters"

    from custom_components.heat_conductor.const import SHUTTER_DEFAULTS

    values = {**SHUTTER_DEFAULTS, CONF_SHUTTER_EVENING: "21:00:00", CONF_SHUTTER_CLOSE_TEMP: -1.0}
    result = await hass.config_entries.options.async_configure(result["flow_id"], values)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    params = shutter_params(shutter_entry.options)
    assert params.default_evening == 21 * 60
    assert params.default_morning == 7 * 60
    assert params.default_close_temp == -1.0
    assert params.sun_min_ratio == pytest.approx(SHUTTER_DEFAULTS[CONF_SHUTTER_SUN_MIN_RATIO] / 100)
    assert CONF_SHUTTER_MORNING not in shutter_entry.options
