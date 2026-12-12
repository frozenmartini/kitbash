"""Constants for the Kitbash integration.

Deliberately no Home Assistant imports here: ``const.py`` and ``model.py`` stay
importable outside a Home Assistant install so the pure-logic tests run anywhere.
"""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "kitbash"
VERSION: Final = "0.5.0"
MANUFACTURER: Final = "Kitbash"

# --- Config entry layout ----------------------------------------------------------
# ``data`` holds what never changes after creation; ``options`` holds what the
# options flow may edit. Editing options reloads the entry, which rebuilds the
# accessory; HAP-python then bumps the config number so the Home app refetches.
CONF_KIND: Final = "kind"
CONF_VALUE_MAPPINGS: Final = "value_mappings"
CONF_SOURCE_ENTITIES: Final = "source_entities"
CONF_SOURCE_GROUP: Final = "source_group"
CONF_PORT: Final = "port"
# Where a device entry is published: written by the Add flow's and the builder's Save into entry.data beside
# kind and port. HomeKit is the only output; an entry saved without one is HomeKit.
CONF_OUTPUT: Final = "output"
OUTPUT_HOMEKIT: Final = "homekit"
CONF_DEV_MODE: Final = "dev_mode"  # configuration.yaml `kitbash: dev_mode: true` -> trace log
DATA_DEV_MODE: Final = "dev_mode"  # hass.data[DOMAIN] key
DATA_PAIRING_QR: Final = "pairing_qr"  # hass.data[DOMAIN] key: entry_id -> (secret, QR SVG)
PAIRING_QR_URL: Final = "/api/kitbash/pairingqr"
# The Report Log (report.py): one capture per install, its episode kept in a Store, its files beside the code.
DATA_REPORT: Final = "report"  # hass.data[DOMAIN] key: the ReportCapture
REPORT_STORE_KEY: Final = f"{DOMAIN}.report"
REPORTS_DIRNAME: Final = "reports"

CONF_FAN: Final = "fan"  # options (legacy, entries made before the parts): fan entity id
CONF_POWER: Final = "power"  # options: fan or switch entity that is on/off
CONF_SPEED: Final = "speed"  # options: fan, number or select entity for RotationSpeed
CONF_DIRECTION: Final = "direction"  # options: fan, select or switch entity for RotationDirection
CONF_DIRECTION_REVERSED: Final = "direction_reversed"  # options: swap Direction On (lit) and Off (unlit)
CONF_OSCILLATE: Final = "oscillate"  # options: fan or switch entity for SwingMode
CONF_MODE: Final = "mode"  # options: fan (presets) or select entity behind TargetFanState
CONF_LIGHT: Final = "light"  # options: light entity id or absent (ceiling fan)
CONF_TEMPERATURE: Final = "temperature"  # options: sensor entity shown as a TemperatureSensor service
CONF_NAMED_SPEEDS: Final = "named_speeds"  # options: one Switch service per speed, named
CONF_AUTO_PRESET: Final = "auto_preset"  # options: mode preset/option that means TargetFanState Auto
CONF_MANUAL_PRESET: Final = "manual_preset"  # options: mode preset/option that means Manual
# options: what a native fan or light would publish of itself but the user left off:
# "direction", "oscillate" (fan), "brightness" (light).
CONF_OMIT: Final = "omit"
# options (a Light from a power switch): one number or input_number entity per part, saved only
# when its switch is on; the power is CONF_POWER.
CONF_BRIGHTNESS: Final = "brightness"
CONF_HUE: Final = "hue"
CONF_SATURATION: Final = "saturation"
CONF_COLOR_TEMPERATURE: Final = "color_temperature"

CONF_SETPOINT: Final = "setpoint"  # thermostat: the target temperature's entity

CONF_THERMOSTAT: Final = "thermostat"  # thermostat: a water_heater or climate entity
CONF_OUTLET_1: Final = "outlet_1"  # barebones: the first outlet
CONF_OUTLET_2: Final = "outlet_2"  # barebones: the second outlet
# Outlets 3-6, each optional. Multi-outlet showers commonly have up to
# **six**, and this kind only ever published two. A slot left empty still gets a
# Valve service -- a padded one with no entity, switched from HomeKit alone --
# so the tile is always six wide without inventing four more helpers.
CONF_OUTLET_3: Final = "outlet_3"
CONF_OUTLET_4: Final = "outlet_4"
CONF_OUTLET_5: Final = "outlet_5"
CONF_OUTLET_6: Final = "outlet_6"
BAREBONES_OUTLET_KEYS: Final = (
    CONF_OUTLET_1,
    CONF_OUTLET_2,
    CONF_OUTLET_3,
    CONF_OUTLET_4,
    CONF_OUTLET_5,
    CONF_OUTLET_6,
)
CONF_TARGET: Final = "target"  # barebones: the number behind HeatingThresholdTemperature
CONF_READING: Final = "reading"  # barebones: an optional temperature sensor
CONF_HEATING: Final = "heating"  # thermostat: entity behind HeatingThresholdTemperature
CONF_COOLING: Final = "cooling"  # thermostat: entity behind CoolingThresholdTemperature
# Thermostat: page 3's dial and per-mode targets, in the target entity's unit;
# Auto's level number; the other mode selects a mode spec names.
CONF_EACH_MODE: Final = "each_mode"
CONF_LEVELS: Final = "levels"
CONF_SETPOINT_MORE: Final = "setpoint_more"  # thermostat: no longer written or read; a saved entry that holds it loads with `setpoint` alone
CONF_MODE_SELECTS: Final = "mode_selects"
CONF_LOCK: Final = "lock"  # the child_lock matching role's key (LockPhysicalControls), not a door lock

CONF_CONTACT: Final = "contact"  # contact sensor: binary_sensor/sensor/input_boolean -> ContactSensor
# Every door-ish binary_sensor device class reads on = open (verified against
# home-assistant.io/integrations/binary_sensor, 2026-09-15) and HomeKit's
# ContactSensorState reads 0 = ContactDetected = closed, so the default mapping is
# on -> 1. An input_boolean has no device class and a contact may be wired either
# way round, and nothing else can correct that once it is published.
CONF_CONTACT_INVERTED: Final = "contact_inverted"  # contact sensor: swap open and closed

KIND_CEILING_FAN: Final = "ceiling_fan"
KIND_FAN: Final = "fan"  # Fanv2 alone, no light: for checking what Home shows of the fan service
# The smallest conforming shower there is, written from scratch 2026-09-14 (dev only): two outlets, a target, an
# optional reading.
KIND_BAREBONES: Final = "barebones"

# One HAP server per config entry, each its own standalone accessory. Ports are
# allocated at flow time from here upwards, skipping any other Kitbash entry's.
# Home Assistant's own HomeKit bridge starts at 21063; stay well clear of it.
DEFAULT_PORT_START: Final = 21200
MAX_PORT: Final = 65535

# HAP-python state (pairings, keys, config number) per entry, in HA's .storage.
PERSIST_FILE_TEMPLATE: Final = "kitbash.{entry_id}.state"

# HomeKit limits. Names longer than this crash some clients.
MAX_NAME_LENGTH: Final = 64

# A number with more levels than this (0-127 or 1-256 MQTT levels, say) is
# offered only as a speed source in the flow's dropdowns, never as a
# direction/oscillate/mode candidate.
MAX_DROPDOWN_LEVELS: Final = 12

# Named speeds cost one extra Switch service each (HA's bridge does the same for
# preset modes), so only a source with few enough levels to be worth naming may
# have them: a 0-127 number would bury the tile and eat the 100-service budget.
MAX_NAMED_SPEEDS: Final = 12

MODEL_FAN: Final = "Fan"

# Dispatcher signal carrying each HomeKit write to the diagnostic sensor.
SIGNAL_WRITE: Final = "kitbash_write_{entry_id}"

# Device-level builder. Existing kinds retain their original entry shape.
KIND_DEVICE: Final = "device"
KIND_SWITCH: Final = "switch"
KIND_LIGHT: Final = "light"
KIND_OUTLET: Final = "outlet"
KIND_THERMOSTAT: Final = "thermostat"
EXTENDED_KINDS: Final = (KIND_THERMOSTAT,)
KIND_TEMPERATURE_SENSOR: Final = "temperature_sensor"
KIND_CONTACT_SENSOR: Final = "contact_sensor"
BASIC_KINDS: Final = (KIND_SWITCH, KIND_LIGHT, KIND_OUTLET, KIND_TEMPERATURE_SENSOR, KIND_CONTACT_SENSOR)
# A Switch or Outlet source of one of these domains is momentary, by its domain alone (HA's HomeKit bridge's
# "activate only" four): a tap On presses or runs it, Off sends nothing, and On goes back Off after
# ``MOMENTARY_RESET_SECONDS`` (HA: 10 s; the owner: 5 s).
MOMENTARY_DOMAINS: Final = ("button", "input_button", "scene", "script")
MOMENTARY_RESET_SECONDS: Final = 5
# A preset switch (Plan D, 2026-12-09): a Switch over one option of a dropdown (``select``, ``input_select``) or one
# preset of a climate or a fan, its source in CONF_POWER. Options: CONF_OPTION, the option it turns on; CONF_OFF, what
# its Off sends: ``{"preset": "<option>"}``, ``{"mode": true}`` (a climate's "Back to regular mode": its current mode
# again) or ``{"speed": true}`` (a fan's "Back to regular speed": its last speed with no preset, else the lowest).
CONF_OPTION: Final = "option"
CONF_OFF: Final = "off"
PRESET_DOMAINS: Final = ("select", "input_select", "climate", "fan")
DEVICE_ACCESSORY_KINDS: Final = (
    KIND_FAN, KIND_LIGHT, KIND_OUTLET, KIND_SWITCH, KIND_TEMPERATURE_SENSOR,
    KIND_CONTACT_SENSOR, KIND_THERMOSTAT,
)
EXTENDED_FIELDS: Final = {
    KIND_THERMOSTAT: (CONF_THERMOSTAT, "hvac_mode", CONF_TEMPERATURE, CONF_SETPOINT, CONF_HEATING, CONF_COOLING, "humidity", "humidity_target"),
}
EXTENDED_NATIVE_DOMAINS: Final = {
    KIND_THERMOSTAT: {CONF_THERMOSTAT: ("climate",), "hvac_mode": ("climate",),
        CONF_TEMPERATURE: ("sensor", "climate"), CONF_SETPOINT: ("climate",),
        CONF_HEATING: ("climate",), CONF_COOLING: ("climate",), "humidity": ("sensor", "climate"),
        "humidity_target": ("climate",)},
}
CONF_ACCESSORIES: Final = "accessories"
CONF_PRIMARY: Final = "primary"
MAX_ACCESSORIES: Final = 16
