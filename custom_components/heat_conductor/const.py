"""Constants for HeatConductor."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "heat_conductor"

UPDATE_INTERVAL: Final = timedelta(seconds=30)
COMMAND_RETRY_INTERVAL: Final = timedelta(seconds=60)
WATCHDOG_INTERVAL: Final = timedelta(seconds=60)
FORECAST_INTERVAL: Final = timedelta(minutes=30)
ISSUE_DELAY: Final = timedelta(minutes=5)
# A release longer than this raises the "long_release" issue.
LONG_RELEASE: Final = timedelta(hours=6)
# Per-room device problems: how long until a repair issue is raised.
ROOM_ISSUE_DELAYS: Final[dict[str, timedelta]] = {
    "device_unavailable": timedelta(minutes=30),
    "battery_low": timedelta(minutes=10),
    "not_responding": timedelta(0),
}
STORAGE_VERSION: Final = 1
STORAGE_SAVE_DELAY: Final = 30
CHANGELOG_MAX_ENTRIES: Final = 500

SUBENTRY_ROOM: Final = "room"

PANEL_URL: Final = "heat-conductor"
PANEL_STATIC_URL: Final = "/heat_conductor_static"
PANEL_ELEMENT: Final = "heat-conductor-panel"

# Entities of the main entry (stored in options)
CONF_BOILER_SWITCH: Final = "boiler_switch"
CONF_FLOW_TEMPERATURE: Final = "flow_temperature"
CONF_RETURN_TEMPERATURE: Final = "return_temperature"
CONF_GAS_FLOW: Final = "gas_flow"
CONF_GAS_METER: Final = "gas_meter"
CONF_BURNER_SENSOR: Final = "burner_sensor"
CONF_OUTDOOR_SENSORS: Final = "outdoor_sensors"
CONF_WEATHER: Final = "weather"
CONF_WATCHDOG_URL: Final = "watchdog_url"
CONF_PRESENCE: Final = "presence_entities"
CONF_DUTY_CYCLE: Final = "duty_cycle_sensor"
CONF_FLOW_SETPOINT: Final = "flow_setpoint_sensor"
CONF_SOLAR_POWER: Final = "solar_power_sensor"
CONF_RELAY_FEEDBACK: Final = "relay_feedback"
CONF_BURNER_LOCK: Final = "burner_lock_sensor"
CONF_BOILER_WINTER_MODE: Final = "boiler_winter_mode"
CONF_PUMP_SENSOR: Final = "pump_sensor"
CONF_BOILER_FLOW_TEMPERATURE: Final = "boiler_flow_temperature"
CONF_BOILER_RETURN_TEMPERATURE: Final = "boiler_return_temperature"
CONF_SLEEP_SENSOR: Final = "sleep_sensor"
CONF_NIGHT_START: Final = "night_start"
CONF_NIGHT_END: Final = "night_end"

# Room subentry
CONF_ROOM_KIND: Final = "kind"
CONF_CLIMATES: Final = "climates"
CONF_VALVES: Final = "valves"
CONF_ROOM_TEMPERATURE: Final = "room_temperature"
CONF_WINDOWS: Final = "windows"
CONF_WEIGHT: Final = "weight"
CONF_SCHEDULE: Final = "schedule"
CONF_COMPENSATION: Final = "compensation"
CONF_SOLAR_GAIN: Final = "solar_gain"
CONF_USAGE_ENTITIES: Final = "usage_entities"
CONF_CURVE_REFERENCE: Final = "curve_reference"
CONF_COVERS: Final = "covers"
CONF_FACADE_AZIMUTH: Final = "facade_azimuth"

# Control parameters (stored in options, in user-facing units)
CONF_START_THRESHOLD: Final = "start_threshold"
CONF_START_CONFIRM: Final = "start_confirm"
CONF_STOP_THRESHOLD: Final = "stop_threshold"
CONF_IMMEDIATE_DEFICIT: Final = "immediate_start_deficit"
CONF_PERSISTENT_DEFICIT: Final = "persistent_deficit"
CONF_PERSISTENT_DEFICIT_TIME: Final = "persistent_deficit_time"
CONF_MAX_DEFICIT_RELEASE: Final = "max_deficit_release"
CONF_DEFICIT_RELEASE_PAUSE: Final = "deficit_release_pause"
CONF_MAX_BURNER_STARTS: Final = "max_burner_starts_per_release"
CONF_NO_RESPONSE_TIME: Final = "no_response_time"
CONF_NO_RESPONSE_RISE: Final = "no_response_rise"
CONF_BATTERY_LOW_THRESHOLD: Final = "battery_low_threshold"
CONF_DEFICIT_FULL_SCALE: Final = "deficit_full_scale"
CONF_MIN_RUN: Final = "min_run"
CONF_MIN_PAUSE: Final = "min_pause"
CONF_MAX_STARTS: Final = "max_starts_per_hour"
CONF_HEATING_LIMIT: Final = "heating_limit"
CONF_FROST_LIMIT: Final = "frost_limit"
CONF_MAX_FLOW_TEMPERATURE: Final = "max_flow_temperature"
CONF_STALE_AFTER: Final = "stale_after"
CONF_MANUAL_OVERRIDE: Final = "manual_override"
CONF_OUTDOOR_SMOOTHING: Final = "outdoor_smoothing"
CONF_BURNER_FLOW_THRESHOLD: Final = "burner_flow_threshold"
CONF_FINISH_BURNER_CYCLE: Final = "finish_burner_cycle"
CONF_FINISH_TIMEOUT: Final = "finish_timeout"
CONF_END_AFTER_BURNER_CYCLE: Final = "end_after_burner_cycle"

PARAMETER_DEFAULTS: Final[dict[str, float]] = {
    CONF_START_THRESHOLD: 25,  # %
    CONF_START_CONFIRM: 5,  # min
    CONF_STOP_THRESHOLD: 10,  # %
    CONF_IMMEDIATE_DEFICIT: 1.0,  # K
    CONF_PERSISTENT_DEFICIT: 0.5,  # K
    CONF_PERSISTENT_DEFICIT_TIME: 45,  # min, 0 = off
    CONF_MAX_DEFICIT_RELEASE: 90,  # min, 0 = off
    CONF_DEFICIT_RELEASE_PAUSE: 45,  # min
    CONF_MAX_BURNER_STARTS: 3,  # per release, 0 = off
    CONF_NO_RESPONSE_TIME: 120,  # min of release, 0 = off
    CONF_NO_RESPONSE_RISE: 0.3,  # K
    CONF_BATTERY_LOW_THRESHOLD: 20,  # %
    CONF_DEFICIT_FULL_SCALE: 1.0,  # K
    CONF_MIN_RUN: 20,  # min
    CONF_MIN_PAUSE: 15,  # min
    CONF_MAX_STARTS: 3,
    CONF_HEATING_LIMIT: 16.0,  # °C
    CONF_FROST_LIMIT: 6.0,  # °C
    CONF_MAX_FLOW_TEMPERATURE: 80.0,  # °C
    CONF_STALE_AFTER: 240,  # min
    CONF_MANUAL_OVERRIDE: 60,  # min
    CONF_OUTDOOR_SMOOTHING: 24,  # h
    CONF_BURNER_FLOW_THRESHOLD: 0.2,  # m³/h
    CONF_FINISH_BURNER_CYCLE: True,  # never cut a running burner
    CONF_FINISH_TIMEOUT: 30,  # min, longest wait for the burner cycle to end
    CONF_END_AFTER_BURNER_CYCLE: True,  # no new burner cycle for marginal demand
}

# Energy constants (stored in options)
CONF_CALORIFIC_VALUE: Final = "calorific_value"
CONF_Z_FACTOR: Final = "z_factor"
CONF_BURNER_MAX_POWER: Final = "burner_max_power"
CONF_CONDENSING_RETURN_LIMIT: Final = "condensing_return_limit"

ENERGY_DEFAULTS: Final[dict[str, float]] = {
    CONF_CALORIFIC_VALUE: 11.2,  # kWh/m³ (Brennwert Hs, see gas bill)
    CONF_Z_FACTOR: 0.95,  # Zustandszahl, see gas bill
    CONF_BURNER_MAX_POWER: 0.0,  # kW (Hi) from the type plate, 0 = unknown
    CONF_CONDENSING_RETURN_LIMIT: 55.0,  # °C
}

# Room control (stored in options)
CONF_DEFAULT_COMFORT: Final = "default_comfort"
CONF_DEFAULT_ECO: Final = "default_eco"
CONF_VACATION_TEMP: Final = "vacation_temperature"
CONF_FROST_TEMP: Final = "frost_temperature"
CONF_WINDOW_TEMP: Final = "window_temperature"
CONF_BOOST_TEMP: Final = "boost_temperature"
CONF_BOOST_DURATION: Final = "boost_duration"
CONF_OVERRIDE_DURATION: Final = "override_duration"
CONF_WRITE_INTERVAL: Final = "write_interval"
CONF_COMPENSATION_MAX: Final = "compensation_max"
CONF_DUTY_CYCLE_LIMIT: Final = "duty_cycle_limit"
CONF_FORCE_MANUAL_MODE: Final = "force_manual_mode"
CONF_ADOPT_TRV_CHANGES: Final = "adopt_trv_changes"

ROOM_CONTROL_DEFAULTS: Final[dict[str, float | bool]] = {
    CONF_DEFAULT_COMFORT: 21.0,  # °C
    CONF_DEFAULT_ECO: 18.0,  # °C
    CONF_VACATION_TEMP: 15.0,  # °C
    CONF_FROST_TEMP: 7.0,  # °C
    CONF_WINDOW_TEMP: 12.0,  # °C
    CONF_BOOST_TEMP: 24.0,  # °C
    CONF_BOOST_DURATION: 30,  # min
    CONF_OVERRIDE_DURATION: 180,  # min
    CONF_WRITE_INTERVAL: 15,  # min
    CONF_COMPENSATION_MAX: 3.0,  # K
    CONF_DUTY_CYCLE_LIMIT: 80,  # %
    CONF_FORCE_MANUAL_MODE: True,
    CONF_ADOPT_TRV_CHANGES: True,
}

# Usage based heating (stored in options)
CONF_USAGE_HOLD: Final = "usage_hold"
CONF_USAGE_IN_ECO: Final = "usage_in_eco"

USAGE_DEFAULTS: Final[dict[str, float | bool]] = {
    CONF_USAGE_HOLD: 30,  # min a room stays "in use" after the last activity
    CONF_USAGE_IN_ECO: True,  # a used room is heated during setback periods too
}

# Automatic vacation (stored in options)
CONF_AUTO_VACATION: Final = "auto_vacation"
CONF_AUTO_VACATION_AFTER: Final = "auto_vacation_after"
CONF_AUTO_VACATION_RETURN: Final = "auto_vacation_return"

VACATION_DEFAULTS: Final[dict[str, float | bool]] = {
    CONF_AUTO_VACATION: True,
    CONF_AUTO_VACATION_AFTER: 48,  # h without anybody at home
    CONF_AUTO_VACATION_RETURN: 180,  # min at home before it ends
}

# Night setback (stored in options)
CONF_SLEEP_CONFIRM: Final = "sleep_confirm"
CONF_WAKE_CONFIRM: Final = "wake_confirm"
CONF_LEARNED_NIGHT: Final = "learned_night"

SLEEP_DEFAULTS: Final[dict[str, float | bool]] = {
    CONF_SLEEP_CONFIRM: 20,  # min the sleep sensor must report sleep
    CONF_WAKE_CONFIRM: 15,  # min it must report awake again
    CONF_LEARNED_NIGHT: True,  # follow the learned night window
}

# Learning and anticipation (stored in options)
CONF_OPTIMUM_START: Final = "optimum_start"
CONF_OPTIMUM_START_MAX_LEAD: Final = "optimum_start_max_lead"
CONF_RESIDUAL_HEAT: Final = "residual_heat"
CONF_USE_FORECAST: Final = "use_forecast"
CONF_SOLAR_REFERENCE: Final = "solar_reference"
CONF_CURVE_SETTING: Final = "curve_setting"
CONF_ARRIVAL_GRACE: Final = "arrival_grace"
CONF_DEFAULT_PREHEAT: Final = "default_preheat"
CONF_WAKE_PREHEAT: Final = "wake_preheat"
CONF_CURVE_TARGET_VALVE: Final = "curve_target_valve"

LEARNING_DEFAULTS: Final[dict[str, float | bool]] = {
    CONF_OPTIMUM_START: True,
    CONF_OPTIMUM_START_MAX_LEAD: 180,  # min
    CONF_RESIDUAL_HEAT: True,
    CONF_USE_FORECAST: True,
    CONF_SOLAR_REFERENCE: 0.0,  # kW peak, 0 = no solar proxy
    CONF_CURVE_SETTING: 0.0,  # heating curve set at the boiler controller, 0 = unknown
    CONF_CURVE_TARGET_VALVE: 85,  # % valve opening of the bottleneck room
    CONF_ARRIVAL_GRACE: 45,  # min an expected arrival is waited for
    CONF_DEFAULT_PREHEAT: 60,  # min preheat while the heat-up rate is unknown
    CONF_WAKE_PREHEAT: True,  # warm up before the night window ends
}

# Heat network (stored in options)
CONF_OPENING_TEMPERATURE: Final = "opening_temperature"
CONF_CO_HEAT_RESERVE: Final = "co_heat_reserve"
CONF_CO_HEAT_HORIZON: Final = "co_heat_horizon"
CONF_PREHEAT_PULL: Final = "preheat_pull"
CONF_RESIDUAL_USE: Final = "residual_use"
CONF_RESIDUAL_MAX: Final = "residual_max"
CONF_TARGET_BURNER_RUN: Final = "target_burner_run"
CONF_DEFAULT_SINK: Final = "default_sink"
CONF_BUNDLE_WAIT: Final = "bundle_wait"
CONF_CO_HEAT_MAX_PER_DAY: Final = "co_heat_max_per_day"

NETWORK_DEFAULTS: Final[dict[str, float | bool]] = {
    CONF_OPENING_TEMPERATURE: 25.0,  # °C written to open a thermostat fully
    CONF_CO_HEAT_RESERVE: 1.0,  # K a comfort room may get above its target
    CONF_CO_HEAT_HORIZON: 180,  # min a co-heated room should last without demand
    CONF_PREHEAT_PULL: 60,  # min a preheat may be pulled forward
    CONF_RESIDUAL_USE: True,  # move the heat left in boiler and pipes into the rooms
    CONF_RESIDUAL_MAX: 15,  # min
    CONF_TARGET_BURNER_RUN: 10,  # min a burner run should last at least
    CONF_DEFAULT_SINK: 4.0,  # fully open radiators the boiler needs, until learned
    CONF_BUNDLE_WAIT: 30,  # min a start may wait for another room, 0 = off
    CONF_CO_HEAT_MAX_PER_DAY: 6,  # co-heats per room and day
}

# Shutter control (stored in options; defaults of new rooms and tuning)
CONF_SHUTTER_CLOSE_TEMP: Final = "shutter_close_temp"
CONF_SHUTTER_OPEN_TEMP: Final = "shutter_open_temp"
CONF_SHUTTER_CLOSE_POSITION: Final = "shutter_close_position"
CONF_SHUTTER_WIND_THRESHOLD: Final = "shutter_wind_threshold"
CONF_SHUTTER_WIND_OFFSET: Final = "shutter_wind_offset"
CONF_SHUTTER_SUN_MIN_ELEVATION: Final = "shutter_sun_min_elevation"
CONF_SHUTTER_SUN_TOLERANCE: Final = "shutter_sun_tolerance"
CONF_SHUTTER_SUN_MIN_RATIO: Final = "shutter_sun_min_ratio"
# Times of day ("HH:MM", options like night_start; not part of ALL_DEFAULTS)
CONF_SHUTTER_EVENING: Final = "shutter_evening"
CONF_SHUTTER_MORNING: Final = "shutter_morning"
DEFAULT_SHUTTER_EVENING: Final = "20:00"
DEFAULT_SHUTTER_MORNING: Final = "07:00"

SHUTTER_DEFAULTS: Final[dict[str, float | bool]] = {
    CONF_SHUTTER_CLOSE_TEMP: 0.0,  # °C outdoor below which shutters close
    CONF_SHUTTER_OPEN_TEMP: 3.0,  # °C outdoor above which they open again
    CONF_SHUTTER_CLOSE_POSITION: 0,  # % position when closed (10 = ventilation slit)
    CONF_SHUTTER_WIND_THRESHOLD: 30.0,  # km/h forecast wind that raises the thresholds
    CONF_SHUTTER_WIND_OFFSET: 1.5,  # K added to the thresholds in wind
    CONF_SHUTTER_SUN_MIN_ELEVATION: 10.0,  # ° sun elevation for solar gain
    CONF_SHUTTER_SUN_TOLERANCE: 70.0,  # ° deviation from the facade azimuth
    CONF_SHUTTER_SUN_MIN_RATIO: 30,  # % of the PV reference power
}

ALL_DEFAULTS: Final[dict[str, float | bool]] = {
    **PARAMETER_DEFAULTS,
    **ENERGY_DEFAULTS,
    **ROOM_CONTROL_DEFAULTS,
    **USAGE_DEFAULTS,
    **VACATION_DEFAULTS,
    **SLEEP_DEFAULTS,
    **LEARNING_DEFAULTS,
    **NETWORK_DEFAULTS,
    **SHUTTER_DEFAULTS,
}
