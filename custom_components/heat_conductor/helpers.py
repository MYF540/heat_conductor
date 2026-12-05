"""Watchdog heartbeat, weather forecast and repair issues."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import logging
from typing import Any

import aiohttp
from homeassistant.const import UnitOfSpeed
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_conversion import SpeedConverter

from .const import DOMAIN, ISSUE_DELAY, LONG_RELEASE, ROOM_ISSUE_DELAYS
from .core.demand import RoomDemand
from .core.engine import EngineResult
from .core.models import BoilerState, Reason
from .core.reachability import (
    ADVICE_LOWER_TARGET,
    ADVICE_RAISE_CURVE,
    ADVICE_RAISE_WEIGHT,
    RoomReachability,
)
from .core.shutters import ForecastPoint

_LOGGER = logging.getLogger(__name__)

HEARTBEAT_TIMEOUT = 5


def control_now() -> datetime:
    """Local time with a fixed UTC offset: durations stay correct across DST changes.

    Python subtracts two datetimes sharing one ZoneInfo by wall clock, so around a
    clock change every timer of the engine would be off by an hour. A fixed offset
    keeps the local calendar fields and makes subtraction exact.

    Known trade-off: calendar arithmetic inside the engine (night window end, weekly
    windows, next night: ``datetime.combine(now.date(), time(), tzinfo=now.tzinfo)``
    plus an offset) uses the UTC offset valid now, so a boundary that lies beyond a
    clock change is off by one hour on those two nights of the year.
    """
    now = dt_util.now()
    return now.replace(tzinfo=timezone(now.utcoffset() or timedelta()))


async def async_send_heartbeat(hass: HomeAssistant, url: str, armed: bool) -> bool:
    """Tell the relay watchdog script that HeatConductor is alive."""
    session = async_get_clientsession(hass)
    try:
        async with asyncio.timeout(HEARTBEAT_TIMEOUT):
            response = await session.get(url, params={"armed": "1" if armed else "0"})
            response.raise_for_status()
    except (aiohttp.ClientError, TimeoutError) as err:
        _LOGGER.debug("Watchdog heartbeat to %s failed: %s", url, err)
        return False
    return True


async def async_fetch_forecast(
    hass: HomeAssistant, weather_entity: str, now: datetime
) -> tuple[float | None, float | None, tuple[ForecastPoint, ...]]:
    """Mean forecast temperature of the next 6 and 12 hours and all forecast points."""
    for forecast_type in ("hourly", "twice_daily"):
        try:
            response: Any = await hass.services.async_call(
                "weather",
                "get_forecasts",
                {"entity_id": weather_entity, "type": forecast_type},
                blocking=True,
                return_response=True,
            )
        except (HomeAssistantError, ValueError) as err:
            _LOGGER.debug(
                "Forecast %s for %s not available: %s", forecast_type, weather_entity, err
            )
            continue
        forecast = ((response or {}).get(weather_entity) or {}).get("forecast") or []
        points: list[tuple[datetime, float]] = []
        full: list[ForecastPoint] = []
        wind_unit = _wind_unit(hass, weather_entity)
        for item in forecast:
            when = dt_util.parse_datetime(str(item.get("datetime", "")))
            if when is None:
                continue
            temperature = item.get("temperature")
            temperature = float(temperature) if isinstance(temperature, (int, float)) else None
            wind = _wind_kmh(item.get("wind_speed"), wind_unit)
            if temperature is not None:
                points.append((when, temperature))
            if temperature is not None or wind is not None:
                full.append(ForecastPoint(dt_util.as_local(when), temperature, wind))
        if points:
            return _mean_until(points, now, 6), _mean_until(points, now, 12), tuple(full)
    return None, None, ()


def _wind_unit(hass: HomeAssistant, weather_entity: str) -> str:
    state = hass.states.get(weather_entity)
    unit = state.attributes.get("wind_speed_unit") if state else None
    return unit if isinstance(unit, str) and unit else UnitOfSpeed.KILOMETERS_PER_HOUR


def _wind_kmh(value: Any, unit: str) -> float | None:
    """Wind speed in km/h; the forecast uses the unit of the weather entity."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return SpeedConverter.convert(float(value), unit, UnitOfSpeed.KILOMETERS_PER_HOUR)
    except HomeAssistantError:
        return float(value)


def _mean_until(points: list[tuple[datetime, float]], now: datetime, hours: int) -> float | None:
    end = now + timedelta(hours=hours)
    values = [t for when, t in points if now - timedelta(hours=1) <= when <= end]
    return sum(values) / len(values) if values else None


UNREACHABLE_PREFIX = "room_target_unreachable_"


def _de(value: float, digits: int = 1) -> str:
    """German decimal notation."""
    return f"{value:.{digits}f}".replace(".", ",")


def reachability_advice(verdict: RoomReachability) -> str:
    """German sentence for the recommendation of a room."""
    if verdict.advice == ADVICE_RAISE_CURVE:
        if verdict.suggestion:
            return f"Heizkurve um {_de(verdict.suggestion)} anheben"
        return "Heizkurve anheben"
    if verdict.advice == ADVICE_RAISE_WEIGHT:
        return f"Gewichtung des Raums auf {_de(verdict.suggestion or 2.0, 0)} erhöhen"
    if verdict.advice == ADVICE_LOWER_TARGET and verdict.suggestion is not None:
        return f"Komforttemperatur auf {_de(verdict.suggestion)} °C senken"
    return ""


# Central issues that are a hint, not a failure.
WARNING_ISSUES = frozenset({"long_release"})


@dataclass
class IssueTracker:
    """Raises repair issues for problems that last longer than ISSUE_DELAY."""

    hass: HomeAssistant
    since: dict[str, datetime] = field(default_factory=dict)
    active: set[str] = field(default_factory=set)
    # Placeholders of the raised room issues, to refresh a changed entity list.
    room_texts: dict[str, dict[str, str]] = field(default_factory=dict)

    def update(self, result: EngineResult, now: datetime, watchdog_problem: bool) -> None:
        """Create or delete issues according to the latest result."""
        decision = result.decision
        conditions = {
            "no_data": decision.state is BoilerState.FAILSAFE and decision.reason is Reason.NO_DATA,
            "relay_unavailable": decision.reason is Reason.RELAY_UNAVAILABLE,
            "watchdog_unreachable": watchdog_problem,
            "relay_feedback_mismatch": result.diagnosis.relay_mismatch,
            "boiler_summer_mode": result.diagnosis.summer_mode_conflict,
            "boiler_not_heating": result.diagnosis.not_heating,
            "long_release": (
                result.release_stats.running is not None
                and result.release_stats.running > LONG_RELEASE
            ),
        }
        for issue_id, present in conditions.items():
            if not present:
                self.since.pop(issue_id, None)
                if issue_id in self.active:
                    ir.async_delete_issue(self.hass, DOMAIN, issue_id)
                    self.active.discard(issue_id)
                continue
            started = self.since.setdefault(issue_id, now)
            if issue_id not in self.active and now - started >= ISSUE_DELAY:
                ir.async_create_issue(
                    self.hass,
                    DOMAIN,
                    issue_id,
                    is_fixable=False,
                    severity=(
                        ir.IssueSeverity.WARNING
                        if issue_id in WARNING_ISSUES
                        else ir.IssueSeverity.ERROR
                    ),
                    translation_key=issue_id,
                )
                self.active.add(issue_id)

    def update_rooms(
        self,
        rooms: tuple[RoomDemand, ...],
        entities: Mapping[str, Mapping[str, tuple[str, ...]]],
        now: datetime,
    ) -> None:
        """Create or delete the per-room device issues.

        ``entities`` maps a room id to the entity ids behind each problem.
        """
        wanted: dict[str, tuple[str, dict[str, str]]] = {}
        for room in rooms:
            for problem in room.problems:
                ids = entities.get(room.room_id, {}).get(problem, ())
                wanted[f"room_{problem}_{room.room_id}"] = (
                    problem,
                    {"room": room.name, "entities": ", ".join(ids)},
                )
        for issue_id in [i for i in self.since if i.startswith("room_") and i not in wanted]:
            del self.since[issue_id]
        for issue_id in [
            i
            for i in self.active
            if i.startswith("room_") and not i.startswith(UNREACHABLE_PREFIX) and i not in wanted
        ]:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            self.active.discard(issue_id)
            self.room_texts.pop(issue_id, None)
        for issue_id, (problem, placeholders) in wanted.items():
            started = self.since.setdefault(issue_id, now)
            if now - started < ROOM_ISSUE_DELAYS[problem]:
                continue
            if issue_id in self.active and self.room_texts.get(issue_id) == placeholders:
                continue
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key=f"room_{problem}",
                translation_placeholders=placeholders,
            )
            self.active.add(issue_id)
            self.room_texts[issue_id] = placeholders

    def update_reachability(
        self, verdicts: tuple[RoomReachability, ...], names: Mapping[str, str]
    ) -> None:
        """Create, refresh or delete the "target not reachable" hints.

        The verdict already spans days, so no further delay is applied.
        """
        wanted = {
            f"{UNREACHABLE_PREFIX}{v.room_id}": {
                "room": names.get(v.room_id, v.room_id),
                "share": f"{round((v.short_share or 0.0) * 100)}",
                "deficit": _de(v.short_deficit or 0.0),
                "advice": reachability_advice(v),
            }
            for v in verdicts
            if v.unreachable
        }
        for issue_id in [
            i for i in self.active if i.startswith(UNREACHABLE_PREFIX) and i not in wanted
        ]:
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
            self.active.discard(issue_id)
            self.room_texts.pop(issue_id, None)
        for issue_id, placeholders in wanted.items():
            if issue_id in self.active and self.room_texts.get(issue_id) == placeholders:
                continue
            ir.async_create_issue(
                self.hass,
                DOMAIN,
                issue_id,
                is_fixable=False,
                severity=ir.IssueSeverity.WARNING,
                translation_key="room_target_unreachable",
                translation_placeholders=placeholders,
            )
            self.active.add(issue_id)
            self.room_texts[issue_id] = placeholders

    def clear(self) -> None:
        """Remove all issues (on unload)."""
        for issue_id in list(self.active):
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
        self.active.clear()
        self.since.clear()
        self.room_texts.clear()
