"""The Fan type's HomeKit shape: one primary Fanv2 from the parts; the direction is the ``Direction`` unit's.

Pure data. Rows in iid order (Active, then the optional characteristics in the order the old fan class
requested them). A batch is planned in HA's own Fan accessory order and sent at once; Off wins and drops
the rest of the batch, direction included (HA's way: the rest would turn the fan on again), and speed comes after
the settings so the fan ends at the speed asked for. A native fan turned on with a speed starts at it in one
``fan.turn_on``. Direction is owned by ``Direction`` (``homekit/behaviours.py``): not a recovery part and never
read in the push loop; a tap is sent at once, the fan on or off.
"""

from __future__ import annotations

from ...const import CONF_DIRECTION, CONF_MODE, CONF_OSCILLATE, CONF_POWER, CONF_SPEED, MODEL_FAN
from ...homekit.declaration import BEHAVIOUR, CHOICE, FLAG, ON_OFF, PERCENT, Declaration, Row, ServiceDecl

DECLARATION = Declaration(
    type_id="fan",
    category="FAN",
    services=(
        ServiceDecl(
            "Fanv2",
            rows=(
                Row("Active", ON_OFF, "power_entity_id", CONF_POWER, attr="char_active", writer="_set_power"),
                # Seeded at the top, not 0: HomeKit treats a stored 0 as off and would restore 100 on the next
                # turn-on. Pushed only while power is on (turn-on restores it); 0 or no level turns power off.
                Row("RotationSpeed", PERCENT, "speed", CONF_SPEED, attr="char_speed", writer="_set_speed",
                    level_writer="_write_speed", standby=CONF_POWER, zero_off=CONF_POWER, seed="max",
                    props="homekit_props", attribute="percentage", native=("fan",), validator="_valid_speed"),
                # Seeded from the live direction (else 1, Off: the unlit button).
                Row("RotationDirection", BEHAVIOUR, "direction", CONF_DIRECTION, attr="char_direction",
                    writer="_set_direction", recovery=False),
                Row("SwingMode", FLAG, "oscillate", CONF_OSCILLATE, attr="char_swing", writer="_set_oscillate",
                    standby=CONF_POWER, standby_push=False, attribute="oscillating", native=("fan",),
                    validator="_valid_swing"),
                Row("TargetFanState", CHOICE, "mode", CONF_MODE, attr="char_target",
                    writer="_set_target_fan_state", standby=CONF_POWER, standby_push=False,
                    attribute="preset_mode", native=("fan",), validator="_valid_mode"),
            ),
            primary=True,
            uid=CONF_POWER,
            setter="_set_chars",
        ),
    ),
    off_wins=True,
    order=("Active", "SwingMode", "RotationDirection", "RotationSpeed", "TargetFanState"),
    push_order=("Active", "TargetFanState", "RotationSpeed", "SwingMode"),
    behaviours=(("Direction", CONF_DIRECTION, "_direction"),),
    service_count=1,
    # A light, a temperature sensor and named speeds are separate accessories.
    refuse=("light_entity_id", "temperature_entity_id", "speed_names"),
    info_model=MODEL_FAN,
    merge=False,
    starts=((("fan", "turn_on"), "RotationSpeed", "percentage"),),
)
