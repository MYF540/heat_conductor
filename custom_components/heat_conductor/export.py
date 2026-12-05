"""Data export: series catalogue and the download endpoint (CSV/JSON)."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from functools import partial
import json
from pathlib import Path
from typing import Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import IntegrationNotFound, async_get_integration
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import HeatConductorCoordinator
from .core import export as core_export
from .core.export import ResampledSeries, SeriesInfo, StatRow
from .core.models import RoomKind
from .params import PARAMS

EXPORT_URL = "/api/heat_conductor/export"
_VIEW_REGISTERED = f"{DOMAIN}_export_view_registered"
_GERMAN_NAMES = f"{DOMAIN}_export_names"

MAX_STATES_DAYS = 31
MAX_STATISTICS_DAYS = 366
# How far back the last statistics value is searched for an entity without a recorded state.
START_LOOKBACK = timedelta(days=3)
DEFAULT_INTERVAL = 900
DATASETS = ("series", "learning", "changelog", "daily")
FORMATS = ("csv", "json")
SOURCES = ("auto", "states", "statistics")

# Central entities in display order; any other registered central sensor follows alphabetically.
CENTRAL_ORDER = (
    "total_demand",
    "heat_request",
    "burner_active",
    "release_share",
    "burner_share",
    "outdoor_temperature",
    "outdoor_temperature_smoothed",
    "boiler_state",
    "decision_reason",
    "temperature_spread",
    "gas_volume",
    "gas_energy",
    "burner_power",
    "burner_modulation",
    "boiler_starts_today",
    "boiler_runtime_today",
    "longest_release_today",
    "max_release_burner_starts_today",
    "burner_starts_today",
    "burner_runtime_today",
)
# (entity key suffix, series key part, fallback German name) per room.
ROOM_SERIES = (
    ("room_temperature", "temperature", "Temperatur"),
    ("room_target", "target", "Solltemperatur"),
    ("room_demand", "demand", "Bedarf"),
    ("room_valve", "valve", "Ventilöffnung"),
    ("room_status", "status", "Status"),
)
SOURCE_SERIES = (
    ("flow_temperature", "Vorlauftemperatur (Quelle)"),
    ("return_temperature", "Rücklauftemperatur (Quelle)"),
    ("boiler_flow_temperature", "Kessel-Vorlauftemperatur (Quelle)"),
    ("boiler_return_temperature", "Kessel-Rücklauftemperatur (Quelle)"),
)
CENTRAL_GROUP_NAME = "Zentral"


class ExportError(Exception):
    """A request problem that is reported to the user as HTTP 400."""


def _coordinator(hass: HomeAssistant) -> HeatConductorCoordinator | None:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    return entries[0].runtime_data if entries else None


def _read_names() -> dict[str, dict[str, str]]:
    path = Path(__file__).parent / "translations" / "de.json"
    try:
        entity = json.loads(path.read_text(encoding="utf-8")).get("entity", {})
    except OSError, ValueError:
        return {}
    return {
        platform: {key: value["name"] for key, value in items.items() if "name" in value}
        for platform, items in entity.items()
    }


async def _german_names(hass: HomeAssistant) -> dict[str, dict[str, str]]:
    if _GERMAN_NAMES not in hass.data:
        hass.data[_GERMAN_NAMES] = await hass.async_add_executor_job(_read_names)
    return hass.data[_GERMAN_NAMES]


def _describe(
    hass: HomeAssistant, registry_entry: er.RegistryEntry | None, entity_id: str
) -> tuple[str | None, bool, bool, str | None]:
    """Return (unit, numeric, statistics, fallback name) for an entity."""
    state = hass.states.get(entity_id)
    attrs: dict[str, Any] = state.attributes if state else {}
    unit = attrs.get("unit_of_measurement")
    state_class = attrs.get("state_class")
    if state is None and registry_entry is not None:
        unit = registry_entry.unit_of_measurement
        state_class = (registry_entry.capabilities or {}).get("state_class")
    domain = entity_id.split(".", 1)[0]
    enum = bool(attrs.get("options")) or (
        registry_entry is not None and bool((registry_entry.capabilities or {}).get("options"))
    )
    numeric = domain == "sensor" and not enum and bool(unit or state_class)
    if state is not None and numeric is False and domain == "sensor" and not enum:
        # No unit and no state class: numeric only if the current value parses.
        numeric = core_export.parse_value(state.state, True) is not None
    name = attrs.get("friendly_name") or (registry_entry.original_name if registry_entry else None)
    return unit, numeric, bool(state_class), name


def _keep_days(hass: HomeAssistant) -> int | None:
    if "recorder" not in hass.config.components:
        return None
    try:
        from homeassistant.components.recorder import get_instance

        keep = get_instance(hass).keep_days
    except KeyError, AttributeError:
        return None
    return int(keep) if keep else None


async def async_list_series(
    hass: HomeAssistant, coordinator: HeatConductorCoordinator
) -> list[dict[str, Any]]:
    """All series that can be exported (entities that exist)."""
    names = await _german_names(hass)
    registry = er.async_get(hass)
    entry = coordinator.config_entry
    result: list[dict[str, Any]] = []

    def add(
        key: str,
        name: str,
        group: str,
        group_name: str,
        entity_id: str,
        reg: er.RegistryEntry | None,
    ) -> None:
        unit, numeric, statistics, _ = _describe(hass, reg, entity_id)
        result.append(
            {
                "key": key,
                "name": name,
                "group": group,
                "group_name": group_name,
                "entity_id": entity_id,
                "unit": unit,
                "numeric": numeric,
                "statistics": statistics,
            }
        )

    # Central sensors and binary sensors (unique id "<entry_id>_<key>").
    prefix = f"{entry.entry_id}_"
    central: dict[str, er.RegistryEntry] = {}
    for reg in er.async_entries_for_config_entry(registry, entry.entry_id):
        if reg.domain in ("sensor", "binary_sensor") and reg.unique_id.startswith(prefix):
            central[reg.unique_id[len(prefix) :]] = reg
    order = {key: index for index, key in enumerate(CENTRAL_ORDER)}
    for key in sorted(central, key=lambda k: (order.get(k, len(order)), k)):
        reg = central[key]
        _, _, _, fallback = _describe(hass, reg, reg.entity_id)
        name = names.get(reg.domain, {}).get(key) or fallback or key
        add(key, name, "central", CENTRAL_GROUP_NAME, reg.entity_id, reg)

    # Flow/return source entities configured by the user.
    for key, name in SOURCE_SERIES:
        if (source := getattr(coordinator.entities, key, None)) is not None:
            add(key, name, "central", CENTRAL_GROUP_NAME, source, registry.async_get(source))

    # Per room: temperature, target, demand, valve, status.
    for room in coordinator.rooms:
        for suffix, part, fallback_name in ROOM_SERIES:
            entity_id = registry.async_get_entity_id("sensor", DOMAIN, f"{room.room_id}_{suffix}")
            if entity_id is None:
                continue
            add(
                f"room:{room.room_id}:{part}",
                names.get("sensor", {}).get(suffix) or fallback_name,
                room.room_id,
                room.name,
                entity_id,
                registry.async_get(entity_id),
            )
    return result


async def async_series_result(
    hass: HomeAssistant, coordinator: HeatConductorCoordinator
) -> dict[str, Any]:
    """Result of the ``heat_conductor/export_series`` command."""
    return {
        "series": await async_list_series(hass, coordinator),
        "keep_days": _keep_days(hass),
    }


def _parse_time(raw: str | None, label: str) -> datetime:
    if not raw:
        raise ExportError(f"Parameter '{label}' fehlt (ISO-Zeitpunkt erwartet).")
    parsed = dt_util.parse_datetime(raw)
    if parsed is None:
        raise ExportError(f"Parameter '{label}' ist kein gültiger ISO-Zeitpunkt: {raw}")
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt_util.get_default_time_zone())
    return dt_util.as_local(parsed)


def _csv_options(query: Any) -> tuple[str, str]:
    delimiter = query.get("delimiter", ";")
    decimal = query.get("decimal", ",")
    if delimiter not in (";", ",", "\t") or decimal not in (",", "."):
        raise ExportError("delimiter muss ; , oder Tab sein, decimal muss , oder . sein.")
    if delimiter == decimal:
        raise ExportError("delimiter und decimal dürfen nicht gleich sein.")
    return delimiter, decimal


async def _integration_version(hass: HomeAssistant) -> str | None:
    try:
        return str((await async_get_integration(hass, DOMAIN)).version)
    except IntegrationNotFound:
        return None


async def _meta(
    hass: HomeAssistant, coordinator: HeatConductorCoordinator, dataset: str, now: datetime
) -> dict[str, Any]:
    """Common ``meta`` of every JSON dataset: version and the effective parameters."""
    return {
        "dataset": dataset,
        "version": await _integration_version(hass),
        "params": {meta.key: coordinator.options.get(meta.key, meta.default) for meta in PARAMS},
        "created": now.isoformat(),
    }


def _states_to_points(states: list[State]) -> core_export.Points:
    return [(state.last_updated, state.state) for state in states]


async def _query_states(
    hass: HomeAssistant, entity_ids: list[str], start: datetime, end: datetime
) -> dict[str, list[State]]:
    from homeassistant.components.recorder import get_instance, history

    return await get_instance(hass).async_add_executor_job(
        partial(
            history.get_significant_states,
            hass,
            start,
            end,
            entity_ids,
            None,
            True,
            False,
            False,
            True,
            False,
        )
    )


async def _query_statistics(
    hass: HomeAssistant, entity_ids: list[str], start: datetime, end: datetime
) -> dict[str, list[StatRow]]:
    from homeassistant.components.recorder import get_instance
    from homeassistant.components.recorder.statistics import statistics_during_period

    raw = await get_instance(hass).async_add_executor_job(
        partial(
            statistics_during_period,
            hass,
            dt_util.as_utc(start),
            dt_util.as_utc(end),
            set(entity_ids),
            "hour",
            None,
            {"mean", "min", "max", "state", "sum"},
        )
    )
    return {
        entity_id: [
            StatRow(
                start=dt_util.utc_from_timestamp(row["start"]),
                mean=row.get("mean"),
                min=row.get("min"),
                max=row.get("max"),
                state=row.get("state"),
                sum=row.get("sum"),
            )
            for row in rows
        ]
        for entity_id, rows in raw.items()
    }


async def _add_start_values(
    hass: HomeAssistant,
    raw_data: list[tuple[SeriesInfo, core_export.Points]],
    with_statistics: set[str],
    start: datetime,
) -> None:
    """Give every series a value at ``start`` when the recorder returned none.

    An entity that did not change for longer than the recorder keeps history has no state
    row left. Its current state counts if it is older than ``start``; a numeric entity
    that changed since falls back to the last long-term statistics mean before ``start``.
    """
    fallback: list[tuple[SeriesInfo, core_export.Points]] = []
    for info, points in raw_data:
        if any(moment <= start for moment, _ in points):
            continue
        current = hass.states.get(info.entity_id)
        if current is not None and current.last_changed <= start:
            points.insert(0, (start, current.state))
        elif info.numeric and info.entity_id in with_statistics:
            fallback.append((info, points))
    if not fallback:
        return
    stats = await _query_statistics(
        hass, [info.entity_id for info, _ in fallback], start - START_LOOKBACK, start
    )
    for info, points in fallback:
        means = [row.mean for row in stats.get(info.entity_id, []) if row.mean is not None]
        if means:
            points.insert(0, (start, means[-1]))


def _resample_series(
    info: SeriesInfo,
    points: core_export.Points,
    grid: list[datetime],
    interval: int,
    end: datetime,
    start: datetime,
) -> ResampledSeries:
    """Resample one series; binary sensors become the share of time they were on (0..1)."""
    if info.entity_id.startswith("binary_sensor."):
        points = [(moment, core_export.binary_to_number(raw)) for moment, raw in points]
        info = replace(info, unit="Anteil an", numeric=True)
    elif not info.numeric:
        points = core_export.anchor_start(points, start, grid[0])
    return ResampledSeries(info, core_export.resample(points, grid, interval, end, info.numeric))


def _filename(dataset: str, start: datetime, end: datetime, extension: str) -> str:
    return f"heatconductor_{dataset}_{start:%Y%m%d}-{end:%Y%m%d}.{extension}"


def _response(
    dataset: str, fmt: str, start: datetime, end: datetime, text: str | dict[str, Any]
) -> web.Response:
    filename = _filename(dataset, start, end, fmt)
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    if fmt == "csv":
        assert isinstance(text, str)
        return web.Response(
            body=text.encode("utf-8"), content_type="text/csv", charset="utf-8", headers=headers
        )
    body = json.dumps(text, ensure_ascii=False, default=str)
    return web.Response(
        body=body.encode("utf-8"),
        content_type="application/json",
        charset="utf-8",
        headers=headers,
    )


class HeatConductorExportView(HomeAssistantView):
    """Download historical data as CSV or JSON (admins only)."""

    url = EXPORT_URL
    name = "api:heat_conductor:export"
    requires_auth = True

    async def get(self, request: web.Request) -> web.Response:
        """Handle a download."""
        user = request.get("hass_user")
        if user is None or not user.is_admin:
            return self.json_message("Administratorrechte erforderlich.", 403)
        hass: HomeAssistant = request.app["hass"]
        if (coordinator := _coordinator(hass)) is None:
            return self.json_message("HeatConductor ist nicht geladen.", 503)
        query = request.query
        dataset = query.get("dataset", "series")
        fmt = query.get("format", "csv")
        try:
            if dataset not in DATASETS:
                raise ExportError(f"dataset muss {' | '.join(DATASETS)} sein.")
            if fmt not in FORMATS:
                raise ExportError("format muss csv oder json sein.")
            delimiter, decimal = _csv_options(query)
            if dataset == "series":
                return await self._series(hass, coordinator, query, fmt, delimiter, decimal)
            if dataset == "daily":
                return await self._daily(hass, coordinator, query, fmt, delimiter, decimal)
            return await self._table(hass, coordinator, dataset, fmt, delimiter, decimal)
        except ExportError as err:
            return self.json_message(str(err), 400)

    async def _table(
        self,
        hass: HomeAssistant,
        coordinator: HeatConductorCoordinator,
        dataset: str,
        fmt: str,
        delimiter: str,
        decimal: str,
    ) -> web.Response:
        tz = dt_util.get_default_time_zone()
        now = dt_util.now()
        if dataset == "learning":
            rows = [
                {"room_id": room.room_id, "room": room.name, **entry}
                for room in coordinator.rooms
                if room.kind is RoomKind.REGULATED
                for entry in list(coordinator.engine.learner.room(room.room_id).history)
            ]
            rows.sort(key=lambda r: (r["room"], r["day"]))
            if fmt == "csv":
                payload: str | dict[str, Any] = core_export.write_learning_csv(
                    rows, delimiter, decimal
                )
            else:
                payload = {"meta": await _meta(hass, coordinator, "learning", now), "rows": rows}
        else:
            entries = list(coordinator.changelog)
            if fmt == "csv":
                payload = core_export.write_changelog_csv(entries, tz, delimiter, decimal)
            else:
                payload = {
                    "meta": await _meta(hass, coordinator, "changelog", now),
                    "entries": entries,
                }
        return _response(dataset, fmt, now, now, payload)

    async def _daily(
        self,
        hass: HomeAssistant,
        coordinator: HeatConductorCoordinator,
        query: Any,
        fmt: str,
        delimiter: str,
        decimal: str,
    ) -> web.Response:
        """One row per local day from the long-term statistics of the ``*_today`` sensors."""
        if "recorder" not in hass.config.components:
            raise ExportError("Der Recorder läuft nicht, es gibt keine Verlaufsdaten.")
        now = dt_util.now()
        start = _parse_time(query.get("start"), "start")
        end = min(_parse_time(query.get("end"), "end"), now)
        if start >= end:
            raise ExportError("start muss vor end (und in der Vergangenheit) liegen.")
        tz = dt_util.get_default_time_zone()
        days = core_export.daily_days(start, end, tz)
        if len(days) > MAX_STATISTICS_DAYS:
            raise ExportError(f"Tageswerte sind auf {MAX_STATISTICS_DAYS} Tage begrenzt.")
        registry = er.async_get(hass)
        prefix = coordinator.config_entry.entry_id
        entity_ids = {
            sensor: entity_id
            for _, sensor, _, _ in core_export.DAILY_COLUMNS
            if (entity_id := registry.async_get_entity_id("sensor", DOMAIN, f"{prefix}_{sensor}"))
        }
        first_day = datetime.combine(days[0], datetime.min.time(), tz)
        raw = (
            await _query_statistics(hass, list(entity_ids.values()), first_day, end)
            if entity_ids
            else {}
        )
        stats = {sensor: raw.get(entity_id, []) for sensor, entity_id in entity_ids.items()}
        rows = core_export.daily_rows(days, stats, tz)
        if fmt == "csv":
            payload: str | dict[str, Any] = core_export.write_daily_csv(rows, delimiter, decimal)
        else:
            payload = {"meta": await _meta(hass, coordinator, "daily", now), "rows": rows}
        return _response("daily", fmt, start, end, payload)

    async def _series(
        self,
        hass: HomeAssistant,
        coordinator: HeatConductorCoordinator,
        query: Any,
        fmt: str,
        delimiter: str,
        decimal: str,
    ) -> web.Response:
        if "recorder" not in hass.config.components:
            raise ExportError("Der Recorder läuft nicht, es gibt keine Verlaufsdaten.")
        now = dt_util.now()
        start = _parse_time(query.get("start"), "start")
        end = min(_parse_time(query.get("end"), "end"), now)
        if start >= end:
            raise ExportError("start muss vor end (und in der Vergangenheit) liegen.")

        try:
            interval = int(query.get("interval", DEFAULT_INTERVAL))
        except ValueError:
            interval = 0
        if interval not in core_export.ALLOWED_INTERVALS:
            raise ExportError("interval muss 300, 900 oder 3600 Sekunden sein.")

        source = query.get("source", "auto")
        if source not in SOURCES:
            raise ExportError("source muss auto, states oder statistics sein.")
        if source == "auto":
            keep_days = _keep_days(hass)
            old = keep_days is not None and start < now - timedelta(days=keep_days)
            source = "statistics" if old else "states"
        span = end - start
        if source == "states" and span > timedelta(days=MAX_STATES_DAYS):
            raise ExportError(
                f"Rohdaten sind auf {MAX_STATES_DAYS} Tage begrenzt; "
                "kürzeren Zeitraum wählen oder Stundenwerte (statistics) nutzen."
            )
        if source == "statistics" and span > timedelta(days=MAX_STATISTICS_DAYS):
            raise ExportError(f"Stundenwerte sind auf {MAX_STATISTICS_DAYS} Tage begrenzt.")

        catalogue = {item["key"]: item for item in await async_list_series(hass, coordinator)}
        wanted = [key for key in (query.get("series") or "").split(",") if key.strip()]
        if wanted:
            unknown = [key for key in wanted if key not in catalogue]
            if unknown:
                raise ExportError(f"Unbekannte Serien: {', '.join(unknown)}")
            chosen = [catalogue[key] for key in dict.fromkeys(wanted)]
        else:
            chosen = list(catalogue.values())
        if source == "statistics":
            chosen = [item for item in chosen if item["statistics"] and item["numeric"]]
        if not chosen:
            raise ExportError("Keine passenden Serien (für Stundenwerte nur Messwerte).")

        def info(item: dict[str, Any]) -> SeriesInfo:
            label = item["name"]
            if item["group"] != "central":
                label = f"{item['group_name']} {label}"
            return SeriesInfo(item["key"], label, item["entity_id"], item["unit"], item["numeric"])

        infos = [info(item) for item in chosen]
        entity_ids = [item.entity_id for item in infos]
        tz = dt_util.get_default_time_zone()
        meta = {
            **await _meta(hass, coordinator, "series", now),
            "source": source,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "interval": 3600 if source == "statistics" else interval,
        }
        if source == "statistics":
            stats = await _query_statistics(hass, entity_ids, start, end)
            stat_data = [(i, stats.get(i.entity_id, [])) for i in infos]
            if fmt == "csv":
                payload: str | dict[str, Any] = core_export.write_statistics_csv(
                    stat_data, tz, delimiter, decimal
                )
            else:
                payload = core_export.statistics_to_json(meta, stat_data, tz)
        else:
            states = await _query_states(hass, entity_ids, start, end)
            raw_data = [(i, _states_to_points(states.get(i.entity_id, []))) for i in infos]
            await _add_start_values(
                hass, raw_data, {c["entity_id"] for c in chosen if c["statistics"]}, start
            )
            if fmt == "csv":
                grid_start = core_export.floor_to_interval(start, interval)
                grid = core_export.build_grid(grid_start, end, interval)
                resampled = [
                    _resample_series(i, points, grid, interval, end, start)
                    for i, points in raw_data
                ]
                payload = core_export.write_wide_csv(grid, resampled, tz, delimiter, decimal)
            else:
                payload = core_export.raw_to_json(meta, raw_data, tz)
        return _response("series", fmt, start, end, payload)


def async_register_export_view(hass: HomeAssistant) -> None:
    """Register the download endpoint once (skipped when there is no HTTP server)."""
    if hass.data.get(_VIEW_REGISTERED) or getattr(hass, "http", None) is None:
        return
    hass.http.register_view(HeatConductorExportView())
    hass.data[_VIEW_REGISTERED] = True
