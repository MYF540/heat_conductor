"""Release statistics, share sensors and the long release repair issue."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.heat_conductor.const import DOMAIN

from .conftest import set_inputs


def _entity_id(hass: HomeAssistant, entry: MockConfigEntry, key: str, platform: str = "sensor"):  # type: ignore[no-untyped-def]
    return er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{entry.entry_id}_{key}")


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _advance(
    hass: HomeAssistant, entry: MockConfigEntry, freezer, minutes: float, **inputs
) -> None:  # type: ignore[no-untyped-def]
    freezer.tick(timedelta(minutes=minutes))
    set_inputs(hass, **inputs)  # keep the readings fresh
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()


def _issue(hass: HomeAssistant):  # type: ignore[no-untyped-def]
    return ir.async_get(hass).async_get_issue(DOMAIN, "long_release")


async def test_release_sensors_and_shares(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    set_inputs(hass, target=21.0, current=19.0, valve=100)
    await _setup(hass, entry)
    await _advance(hass, entry, freezer, 1, target=21.0, current=19.0, valve=100)
    await _advance(hass, entry, freezer, 30, target=21.0, current=19.0, valve=100)
    assert entry.runtime_data.data.decision.request_heat

    longest = hass.states.get(_entity_id(hass, entry, "longest_release_today"))
    assert float(longest.state) >= 30
    assert longest.attributes["unit_of_measurement"] == "min"
    starts = hass.states.get(_entity_id(hass, entry, "max_release_burner_starts_today"))
    assert starts.state == "0"
    share = hass.states.get(_entity_id(hass, entry, "release_share"))
    assert share.state == "100"
    assert share.attributes["state_class"] == "measurement"
    assert share.attributes["unit_of_measurement"] == "%"
    # No burner source in this installation: no burner share either.
    assert _entity_id(hass, entry, "burner_share") is None

    room_id = next(r.room_id for r in entry.runtime_data.rooms if r.name == "Bad")
    valve = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{room_id}_room_valve")
    assert valve is not None
    assert hass.states.get(valve).state == "100.0"
    assert hass.states.get(valve).attributes["state_class"] == "measurement"


async def test_long_release_raises_a_warning_and_clears(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    cold = {"target": 21.0, "current": 19.0, "valve": 100}
    set_inputs(hass, **cold)
    await _setup(hass, entry)
    await _advance(hass, entry, freezer, 1, **cold)
    assert entry.runtime_data.data.decision.request_heat

    for _ in range(11):  # 5.5 hours
        await _advance(hass, entry, freezer, 30, **cold)
    assert entry.runtime_data.data.decision.request_heat
    assert _issue(hass) is None

    await _advance(hass, entry, freezer, 30, **cold)
    await _advance(hass, entry, freezer, 10, **cold)
    issue = _issue(hass)
    assert issue is not None
    assert issue.severity is ir.IssueSeverity.WARNING
    assert issue.translation_key == "long_release"

    warm = {"target": 21.0, "current": 23.0, "valve": 0}
    for _ in range(4):
        await _advance(hass, entry, freezer, 20, **warm)
    assert not entry.runtime_data.data.decision.request_heat
    assert _issue(hass) is None
    assert float(hass.states.get(_entity_id(hass, entry, "longest_release_today")).state) > 360
