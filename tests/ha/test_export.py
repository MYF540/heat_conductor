"""Export: series catalogue (WebSocket) and the download endpoint guards."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry, MockUser
from pytest_homeassistant_custom_component.typing import WebSocketGenerator

from custom_components.heat_conductor.export import EXPORT_URL

from .conftest import set_inputs


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    set_inputs(hass)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _call(client: Any, message: dict[str, Any]) -> dict[str, Any]:
    await client.send_json_auto_id(message)
    return await client.receive_json()


async def test_export_series_catalogue(
    hass: HomeAssistant, entry: MockConfigEntry, hass_ws_client: WebSocketGenerator
) -> None:
    await _setup(hass, entry)
    client = await hass_ws_client(hass)
    response = await _call(client, {"type": "heat_conductor/export_series"})
    assert response["success"], response
    result = response["result"]
    assert result["keep_days"] is None  # no recorder in this test module
    by_key = {item["key"]: item for item in result["series"]}

    total = by_key["total_demand"]
    assert total["group"] == "central"
    assert total["name"] == "Gesamtbedarf"
    assert total["unit"] == "%"
    assert total["numeric"] is True
    assert total["statistics"] is True
    assert total["entity_id"].startswith("sensor.")
    assert by_key["heat_request"]["entity_id"].startswith("binary_sensor.")
    assert by_key["heat_request"]["numeric"] is False
    assert by_key["boiler_state"]["numeric"] is False
    assert by_key["boiler_state"]["statistics"] is False
    assert by_key["decision_reason"]["numeric"] is False

    room_id = next(room.room_id for room in hass_rooms(hass) if room.name == "Bad")
    for part in ("temperature", "target", "demand", "valve", "status"):
        item = by_key[f"room:{room_id}:{part}"]
        assert item["group"] == room_id
        assert item["group_name"] == "Bad"
    assert by_key[f"room:{room_id}:temperature"]["unit"] == "°C"
    assert by_key[f"room:{room_id}:status"]["numeric"] is False
    valve = by_key[f"room:{room_id}:valve"]
    assert valve["name"] == "Ventilöffnung"
    assert valve["unit"] == "%"
    assert valve["numeric"] is True
    assert valve["statistics"] is True
    assert by_key["release_share"]["statistics"] is True
    assert by_key["release_share"]["unit"] == "%"
    assert "burner_share" not in by_key  # no burner source configured
    # Order: central first in a stable order.
    keys = [item["key"] for item in result["series"]]
    assert keys.index("total_demand") < keys.index("heat_request") < keys.index("boiler_state")


def hass_rooms(hass: HomeAssistant) -> Any:
    return hass.config_entries.async_entries("heat_conductor")[0].runtime_data.rooms


async def test_export_series_requires_admin(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: WebSocketGenerator,
    hass_read_only_user: MockUser,
    hass_read_only_access_token: str,
) -> None:
    await _setup(hass, entry)
    client = await hass_ws_client(hass, hass_read_only_access_token)
    denied = await _call(client, {"type": "heat_conductor/export_series"})
    assert not denied["success"]
    assert denied["error"]["code"] == "unauthorized"


async def test_export_series_not_loaded(
    hass: HomeAssistant, hass_ws_client: WebSocketGenerator
) -> None:
    from custom_components.heat_conductor import async_setup

    await async_setup(hass, {})
    client = await hass_ws_client(hass)
    response = await _call(client, {"type": "heat_conductor/export_series"})
    assert response["error"]["code"] == "not_loaded"
    assert EXPORT_URL == "/api/heat_conductor/export"
