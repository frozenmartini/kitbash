"""The Thermostat's modes: the stored mode keys and their codes, the words each mode's settings are stored under,
the Auto target kinds, what a climate says it is doing, and the attributes whose change reloads it.

Pure: nothing here imports Home Assistant or HAP-python.
"""

from __future__ import annotations

# Climate attributes whose change rebuilds a thermostat, as HA's bridge reloads on them; ``fan_modes`` too, the
# list a climate's fan-mode levels are read from.
THERMOSTAT_RELOAD_ATTRS = ("hvac_modes", "min_temp", "max_temp", "min_humidity", "max_humidity", "supported_features",
                           "fan_modes")
# What a climate says it is doing, as CurrentHeatingCoolingState (HA's bridge maps it the same).
HVAC_ACTIONS = {"off": 0, "idle": 0, "heating": 1, "preheating": 1, "defrosting": 1,
                "cooling": 2, "drying": 2, "fan": 2}
# The stored mode keys and their HomeKit TargetHeatingCoolingState codes, in Off/Heat/Cool/Auto order.
MODE_CODES = (("mode_off", 0), ("mode_heat", 1), ("mode_cool", 2), ("mode_auto", 3))
MODE_WORDS = {1: "heat", 2: "cool", 3: "auto"}  # each_mode's keys
TARGET_KINDS = ("dial", "two_dials", "levels")  # the last two Auto only
