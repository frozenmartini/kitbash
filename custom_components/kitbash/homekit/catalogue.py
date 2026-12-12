"""HAP service specs the declarations draw on (pure data, no HAP-python import).

Per service: the characteristic it requires (a declaration's head row), the optional ones a declaration
may add, and the value shape an on/off read is pushed as. Lightbulb, Fanv2 and Thermostat; Outlet; Switch.
"""

from __future__ import annotations

NAME_CHARS = ("Name", "ConfiguredName")

# A declaration's ``category`` name -> the HAP accessory category integer (HAP-python's ``CATEGORY_<name>``,
# checked by its tests).
CATEGORIES = {"FAN": 3, "LIGHTBULB": 5, "OUTLET": 7, "SWITCH": 8, "THERMOSTAT": 9}

SERVICES = {
    "Lightbulb": {
        "required": ("On",),
        "optional": ("Brightness", "Hue", "Saturation", "ColorTemperature"),
        "wire": {"On": "bool"},
    },
    "Fanv2": {
        "required": ("Active",),
        "optional": ("RotationSpeed", "RotationDirection", "SwingMode", "TargetFanState"),
        "wire": {"Active": "int", "SwingMode": "int"},
    },
    # HAP-python's own required pair; ``OutletInUse`` is the type's constant row.
    "Outlet": {
        "required": ("On", "OutletInUse"),
        "optional": (),
        "wire": {"On": "bool"},
    },
    # HAP-python's own required characteristic.
    "Switch": {
        "required": ("On",),
        "optional": (),
        "wire": {"On": "bool"},
    },
    # HAP-python's own required characteristics, so the declaration asks only for Name and the optional ones.
    "Thermostat": {
        "required": ("CurrentHeatingCoolingState", "TargetHeatingCoolingState", "CurrentTemperature",
                     "TargetTemperature", "TemperatureDisplayUnits"),
        "optional": ("HeatingThresholdTemperature", "CoolingThresholdTemperature", "CurrentRelativeHumidity",
                     "TargetRelativeHumidity"),
        "wire": {},
    },
}
