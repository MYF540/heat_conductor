"""Binary sensors of HeatConductor."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HeatConductorConfigEntry, HeatConductorCoordinator, RoomConfig
from .core.models import BoilerState, RoomKind, RoomStatus
from .entity import HeatConductorEntity, RoomEntity
from .helpers import control_now


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HeatConductorConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up binary sensors."""
    coordinator = entry.runtime_data
    entities: list[BinarySensorEntity] = [
        HeatRequestSensor(coordinator),
        ProblemSensor(coordinator),
    ]
    if coordinator.has_gas_source or coordinator.burner_sensor is not None:
        entities.append(BurnerActiveSensor(coordinator))
        if coordinator.return_temperature is not None:
            entities.append(CondensingSensor(coordinator))
    if coordinator.entities.watchdog_url is not None:
        entities.append(WatchdogSensor(coordinator))
    if coordinator.entities.presence:
        entities.append(VacationSensor(coordinator))
    if coordinator.entities.sleep_sensor is not None or coordinator.has_night_window:
        entities.append(SleepSensor(coordinator))
    async_add_entities(entities)
    for room in coordinator.rooms:
        room_entities: list[BinarySensorEntity] = []
        if room.device_entities:
            room_entities.append(RoomProblemSensor(coordinator, room))
        if room.kind is not RoomKind.REGULATED:
            async_add_entities(room_entities, config_subentry_id=room.room_id)
            continue
        if room.usage_entities:
            room_entities.append(RoomInUseSensor(coordinator, room))
        if room.climates:
            room_entities.append(RoomCoHeatingSensor(coordinator, room))
        if room_entities:
            async_add_entities(room_entities, config_subentry_id=room.room_id)


class VacationSensor(HeatConductorEntity, BinarySensorEntity):
    """On while the installation is in vacation mode, scheduled or automatic."""

    def __init__(self, coordinator: HeatConductorCoordinator) -> None:
        super().__init__(coordinator, "vacation")

    @property
    def is_on(self) -> bool:
        """Return whether a vacation is running."""
        return self.coordinator.data.vacation_active

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Where the vacation comes from and since when."""
        auto = self.coordinator.engine.auto_vacation
        settings = self.coordinator.settings
        source = "off"
        if settings.vacation_active(control_now()):
            source = "scheduled"
        elif auto.active:
            source = "automatic"
        return {
            "source": source,
            "since": auto.since.isoformat() if auto.since else None,
            "nobody_home_since": auto.absent_since.isoformat() if auto.absent_since else None,
            "automatic_enabled": self.coordinator.engine.vacation_params.enabled,
        }


class SleepSensor(HeatConductorEntity, BinarySensorEntity):
    """On while the home sleeps: night window, sleep sensor or learned night."""

    def __init__(self, coordinator: HeatConductorCoordinator) -> None:
        super().__init__(coordinator, "sleep")

    @property
    def is_on(self) -> bool:
        """Return whether the night setback is active."""
        return self.coordinator.data.sleep.sleeping

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Where the night comes from and since when."""
        sleep = self.coordinator.data.sleep
        return {
            "source": sleep.source.value,
            "since": sleep.since.isoformat() if sleep.since else None,
            "sleep_sensor": sleep.sensor_sleeping,
        }


class RoomProblemSensor(RoomEntity, BinarySensorEntity):
    """On while a device of the room is unreachable, low on battery or not warming the room."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: HeatConductorCoordinator, room: RoomConfig) -> None:
        super().__init__(coordinator, room, "room_problem")

    @property
    def is_on(self) -> bool | None:
        """Return whether the room has a device problem."""
        data = self.room_data
        return bool(data.problems) if data else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """The problems and the unavailable or low-battery entities behind them."""
        data = self.room_data
        problems = data.problems if data else ()
        by_problem = self.coordinator.room_problem_entities.get(self.room.room_id, {})
        entities = sorted({e for p in problems for e in by_problem.get(p, ())})
        return {"problems": list(problems), "entities": entities}


class RoomInUseSensor(RoomEntity, BinarySensorEntity):
    """On while the room counts as in use (activity or hold time)."""

    _attr_device_class = BinarySensorDeviceClass.OCCUPANCY

    def __init__(self, coordinator: HeatConductorCoordinator, room: RoomConfig) -> None:
        super().__init__(coordinator, room, "room_in_use")

    @property
    def is_on(self) -> bool | None:
        """Return whether the room is in use."""
        setpoint = (
            self.coordinator.data.setpoint(self.room.room_id) if self.coordinator.data else None
        )
        return setpoint.room_active if setpoint else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Last detected activity and the configured entities."""
        runtime = self.coordinator.engine.runtime(self.room.room_id)
        last = runtime.last_active_at
        return {
            "last_activity": last.isoformat() if last else None,
            "detection_enabled": runtime.usage_enabled,
            "activity_entities": list(self.room.usage_entities),
        }


class RoomCoHeatingSensor(RoomEntity, BinarySensorEntity):
    """On while the heat network heats this room along."""

    _attr_device_class = BinarySensorDeviceClass.HEAT

    def __init__(self, coordinator: HeatConductorCoordinator, room: RoomConfig) -> None:
        super().__init__(coordinator, room, "co_heating_active")

    def _plan(self):  # type: ignore[no-untyped-def]
        data = self.coordinator.data
        return data.network.room(self.room.room_id) if data else None

    @property
    def is_on(self) -> bool | None:
        """Return whether the room is co-heated right now."""
        plan = self._plan()
        if plan is None:
            return None
        return plan.active and self.coordinator.data.network.executing

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Goal, reason, the next expected demand and whether it is only a preview."""
        plan = self._plan()
        network = self.coordinator.data.network if self.coordinator.data else None
        if plan is None or network is None:
            return {}
        return {
            "preview": plan.active and not network.executing,
            "reason": plan.reason.value if plan.reason else None,
            "goal": round(plan.goal, 1) if plan.goal is not None else None,
            "since": plan.since.isoformat() if plan.since else None,
            "next_demand_in_min": round(plan.need_in.total_seconds() / 60)
            if plan.need_in is not None
            else None,
            "co_heats_today": plan.today,
            "allowed": self.coordinator.engine.runtime(self.room.room_id).co_heat_enabled,
        }


class HeatRequestSensor(HeatConductorEntity, BinarySensorEntity):
    """On while HeatConductor requests heat (in observation mode: virtually)."""

    _attr_device_class = BinarySensorDeviceClass.HEAT

    def __init__(self, coordinator: HeatConductorCoordinator) -> None:
        super().__init__(coordinator, "heat_request")

    @property
    def is_on(self) -> bool:
        """Return whether heat is requested."""
        return self.coordinator.data.decision.request_heat

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Show whether the decision is only simulated and what the boiler reports."""
        diagnosis = self.coordinator.data.diagnosis
        attributes: dict[str, Any] = {
            "observation_mode": self.coordinator.settings.observation_mode,
            "burner_starts_in_release": self.coordinator.data.decision.release_burner_starts,
        }
        if self.coordinator.entities.relay_feedback is not None:
            attributes["boiler_sees_demand"] = diagnosis.relay_feedback
        if self.coordinator.entities.burner_lock is not None:
            attributes["burner_lock_minutes"] = diagnosis.burner_lock_minutes
        return attributes


class BurnerActiveSensor(HeatConductorEntity, BinarySensorEntity):
    """On while the burner actually fires (burner sensor or gas flow)."""

    _attr_device_class = BinarySensorDeviceClass.HEAT

    def __init__(self, coordinator: HeatConductorCoordinator) -> None:
        super().__init__(coordinator, "burner_active")

    @property
    def is_on(self) -> bool | None:
        """Return whether the burner fires."""
        return self.coordinator.data.burner_active


class CondensingSensor(HeatConductorEntity, BinarySensorEntity):
    """On while the burner fires with a return temperature low enough to condense."""

    def __init__(self, coordinator: HeatConductorCoordinator) -> None:
        super().__init__(coordinator, "condensing")

    @property
    def is_on(self) -> bool | None:
        """Return whether the boiler currently condenses."""
        return self.coordinator.data.energy.condensing

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Show the configured limit."""
        return {"return_temperature_limit": self.coordinator.energy_params.condensing_return_limit}


class WatchdogSensor(HeatConductorEntity, BinarySensorEntity):
    """On while the relay watchdog accepts heartbeats."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: HeatConductorCoordinator) -> None:
        super().__init__(coordinator, "watchdog")

    @property
    def is_on(self) -> bool | None:
        """Return whether the watchdog is reachable."""
        return self.coordinator.watchdog_connected()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Last successful heartbeat and whether the watchdog is armed."""
        last = self.coordinator.watchdog_ok_at
        return {
            "last_heartbeat": last.isoformat() if last else None,
            "armed": self.coordinator.actuator_active,
        }


class ProblemSensor(HeatConductorEntity, BinarySensorEntity):
    """On when the controller is in failsafe or a regulated room lacks data."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: HeatConductorCoordinator) -> None:
        super().__init__(coordinator, "problem")

    def _stale_rooms(self) -> list[str]:
        return [
            r.name
            for r in self.coordinator.data.rooms
            if r.kind is RoomKind.REGULATED and r.status in (RoomStatus.STALE, RoomStatus.DEGRADED)
        ]

    @property
    def is_on(self) -> bool:
        """Return whether there is a problem."""
        data = self.coordinator.data
        stale = any(
            r.kind is RoomKind.REGULATED and r.status is RoomStatus.STALE for r in data.rooms
        )
        diagnosis = data.diagnosis
        return (
            data.decision.state is BoilerState.FAILSAFE
            or stale
            or diagnosis.relay_mismatch
            or diagnosis.summer_mode_conflict
            or diagnosis.not_heating
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """List affected rooms and contradictions reported by the boiler."""
        diagnosis = self.coordinator.data.diagnosis
        return {
            "rooms_with_missing_data": self._stale_rooms(),
            "relay_feedback_mismatch": diagnosis.relay_mismatch,
            "boiler_summer_mode": diagnosis.summer_mode_conflict,
            "boiler_not_heating": diagnosis.not_heating,
        }
