"""Device monitoring: unavailable devices and low batteries raise repair issues."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.heat_conductor.const import DOMAIN

from .conftest import CLIMATE_BAD, VALVE_BAD, set_inputs

BATTERY = "binary_sensor.bad_battery"
BATTERY_PERCENT = "sensor.bad_battery_level"


def _room_id(entry: MockConfigEntry, title: str = "Bad") -> str:
    return next(s.subentry_id for s in entry.subentries.values() if s.title == title)


def _issue(hass: HomeAssistant, issue_id: str) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, issue_id)


def _register_thermostat_device(hass: HomeAssistant, *, batteries: bool = True) -> str:
    """Climate and battery entities share one device, as for a HomematicIP thermostat."""
    other = MockConfigEntry(domain="other")
    other.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=other.entry_id, identifiers={("other", "trv")}
    )
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "climate", "other", "c1", suggested_object_id="bad", device_id=device.id
    )
    if batteries:
        _register_batteries(hass, device.id)
    return device.id


def _register_batteries(hass: HomeAssistant, device_id: str) -> None:
    registry = er.async_get(hass)
    registry.async_get_or_create(
        "binary_sensor",
        "other",
        "b1",
        suggested_object_id="bad_battery",
        device_id=device_id,
        original_device_class="battery",
    )
    registry.async_get_or_create(
        "sensor",
        "other",
        "b2",
        suggested_object_id="bad_battery_level",
        device_id=device_id,
        original_device_class="battery",
    )


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def _advance(hass: HomeAssistant, entry: MockConfigEntry, freezer, minutes: float) -> None:  # type: ignore[no-untyped-def]
    freezer.tick(timedelta(minutes=minutes))
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()


def _problem_sensor(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    entity_id = er.async_get(hass).async_get_entity_id(
        "binary_sensor", DOMAIN, f"{_room_id(entry)}_room_problem"
    )
    assert entity_id is not None
    return entity_id


async def test_low_battery_on_the_thermostat_device_raises_an_issue(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    _register_thermostat_device(hass)
    set_inputs(hass)
    hass.states.async_set(BATTERY, "on", {"device_class": "battery"})
    hass.states.async_set(
        BATTERY_PERCENT, "80", {"device_class": "battery", "unit_of_measurement": "%"}
    )
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    issue_id = f"room_battery_low_{_room_id(entry)}"

    assert BATTERY in coordinator.tracked_entities
    assert BATTERY_PERCENT in coordinator.tracked_entities
    assert _issue(hass, issue_id) is None  # not yet: delay

    await _advance(hass, entry, freezer, 11)
    issue = _issue(hass, issue_id)
    assert issue is not None
    assert issue.translation_key == "room_battery_low"
    assert issue.translation_placeholders == {"room": "Bad", "entities": BATTERY}
    assert issue.severity is ir.IssueSeverity.WARNING

    sensor = _problem_sensor(hass, entry)
    state = hass.states.get(sensor)
    assert state.state == "on"
    assert state.attributes["problems"] == ["battery_low"]
    assert state.attributes["entities"] == [BATTERY]
    # A weak battery alone does not exclude the room: the valve and deficit still count.
    assert coordinator.data.room(_room_id(entry)).demand == 1.0

    hass.states.async_set(BATTERY, "off", {"device_class": "battery"})
    await hass.async_block_till_done()
    await _advance(hass, entry, freezer, 1)
    assert _issue(hass, issue_id) is None
    assert hass.states.get(sensor).state == "off"


async def test_percentage_battery_below_the_threshold_counts_as_low(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    _register_thermostat_device(hass)
    set_inputs(hass)
    hass.states.async_set(BATTERY, "off", {"device_class": "battery"})
    hass.states.async_set(
        BATTERY_PERCENT, "15", {"device_class": "battery", "unit_of_measurement": "%"}
    )
    await _setup(hass, entry)
    await _advance(hass, entry, freezer, 11)
    assert _issue(hass, f"room_battery_low_{_room_id(entry)}") is not None
    state = hass.states.get(_problem_sensor(hass, entry))
    assert state.attributes["entities"] == [BATTERY_PERCENT]


async def test_battery_added_later_is_tracked(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    device_id = _register_thermostat_device(hass, batteries=False)
    set_inputs(hass)
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    assert BATTERY not in coordinator.tracked_entities

    _register_batteries(hass, device_id)
    await hass.async_block_till_done()
    assert BATTERY in coordinator.tracked_entities


async def test_valve_unknown_for_half_an_hour_raises_an_issue(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    set_inputs(hass)
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    issue_id = f"room_device_unavailable_{_room_id(entry)}"
    hass.states.async_set(VALVE_BAD, "unknown")

    await _advance(hass, entry, freezer, 1)
    assert _issue(hass, issue_id) is None
    await _advance(hass, entry, freezer, 20)
    assert _issue(hass, issue_id) is None

    await _advance(hass, entry, freezer, 11)
    issue = _issue(hass, issue_id)
    assert issue is not None
    assert issue.translation_placeholders == {"room": "Bad", "entities": VALVE_BAD}
    room = coordinator.data.room(_room_id(entry))
    assert room.problems == ("device_unavailable",)
    # The room does not trigger a cold-room start any more, but still counts in the mean.
    assert coordinator.data.demand.max_deficit is None or coordinator.data.demand.max_deficit <= 0
    assert coordinator.data.decision.holding_rooms == ()
    assert hass.states.get(_problem_sensor(hass, entry)).state == "on"

    set_inputs(hass)
    await _advance(hass, entry, freezer, 1)
    assert _issue(hass, issue_id) is None


async def test_unavailable_climate_is_named_in_the_issue(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    set_inputs(hass)
    await _setup(hass, entry)
    hass.states.async_set(CLIMATE_BAD, "unavailable")
    await _advance(hass, entry, freezer, 1)
    await _advance(hass, entry, freezer, 31)
    issue = _issue(hass, f"room_device_unavailable_{_room_id(entry)}")
    assert issue is not None
    assert issue.translation_placeholders["entities"] == CLIMATE_BAD


async def test_issues_are_removed_on_unload(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    set_inputs(hass)
    await _setup(hass, entry)
    hass.states.async_set(VALVE_BAD, "unknown")
    await _advance(hass, entry, freezer, 1)
    await _advance(hass, entry, freezer, 31)
    issue_id = f"room_device_unavailable_{_room_id(entry)}"
    assert _issue(hass, issue_id) is not None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert _issue(hass, issue_id) is None
