"""Evening and morning time of the shutters per room."""

from __future__ import annotations

from datetime import time

from homeassistant.components.time import TimeEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HeatConductorConfigEntry, HeatConductorCoordinator, RoomConfig
from .entity import RoomEntity

# key -> runtime field
SHUTTER_TIMES = {"shutter_evening": "evening", "shutter_morning": "morning"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HeatConductorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the shutter times."""
    coordinator = entry.runtime_data
    for room in coordinator.rooms:
        if room.covers:
            async_add_entities(
                [RoomShutterTime(coordinator, room, key) for key in SHUTTER_TIMES],
                config_subentry_id=room.room_id,
            )


class RoomShutterTime(RoomEntity, TimeEntity):
    """Evening (closing against expected frost) or morning (end of the quiet period)."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: HeatConductorCoordinator, room: RoomConfig, key: str) -> None:
        super().__init__(coordinator, room, key)
        self._field = SHUTTER_TIMES[key]

    @property
    def available(self) -> bool:
        """Settings do not depend on the evaluation of the room."""
        return self.coordinator.last_update_success

    @property
    def native_value(self) -> time:
        """Time of day."""
        minutes = getattr(self.coordinator.engine.shutter_runtime(self.room.room_id), self._field)
        return time(minutes // 60, minutes % 60)

    async def async_set_value(self, value: time) -> None:
        """Change the time (minute resolution)."""
        await self.coordinator.async_set_room_shutter(
            self.room.room_id, self._field, value.hour * 60 + value.minute
        )
