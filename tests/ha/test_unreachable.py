"""Rooms that do not reach their target raise a repair issue."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.heat_conductor.const import DOMAIN
from custom_components.heat_conductor.core.reachability import DayStats
from custom_components.heat_conductor.helpers import control_now

from .conftest import set_inputs


def _room_id(entry: MockConfigEntry) -> str:
    return next(s.subentry_id for s in entry.subentries.values() if s.title == "Bad")


def _issue(hass: HomeAssistant, entry: MockConfigEntry) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, f"room_target_unreachable_{_room_id(entry)}")


def _history(entry: MockConfigEntry, short_days: int) -> None:
    tracker = entry.runtime_data.engine.learner.reachability
    tracker.days.clear()
    today = control_now().date()
    tracker.days[_room_id(entry)] = {
        today - timedelta(days=offset): DayStats(
            600.0, 300.0 if offset <= short_days else 0.0, 450.0 if offset <= short_days else 0.0
        )
        for offset in range(1, 8)
    }


async def test_issue_is_created_and_cleared(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    set_inputs(hass)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = entry.runtime_data
    assert _issue(hass, entry) is None

    _history(entry, short_days=6)
    freezer.tick(timedelta(minutes=1))
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    issue = _issue(hass, entry)
    assert issue is not None
    assert issue.severity is ir.IssueSeverity.WARNING
    assert issue.translation_key == "room_target_unreachable"
    placeholders = issue.translation_placeholders
    assert placeholders["room"] == "Bad"
    assert placeholders["share"] == "43"  # 6 * 300 of 7 * 600 minutes
    assert placeholders["deficit"] == "1,5"
    assert placeholders["advice"] == "Gewichtung des Raums auf 2 erhöhen"

    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id("sensor", DOMAIN, f"{_room_id(entry)}_room_demand")
    attributes = hass.states.get(entity_id).attributes
    assert attributes["target_unreachable"] is True
    assert attributes["short_share_7d"] == 42.9
    assert attributes["short_deficit"] == 1.5

    # An unrelated room issue update must not remove the hint.
    freezer.tick(timedelta(minutes=1))
    await coordinator.async_refresh()
    assert _issue(hass, entry) is not None

    _history(entry, short_days=2)
    freezer.tick(timedelta(minutes=1))
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert _issue(hass, entry) is None
    assert hass.states.get(entity_id).attributes["target_unreachable"] is False
