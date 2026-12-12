"""The Light type's HomeKit shape: one primary Lightbulb with On and, as the source allows, Brightness, Hue,
Saturation and ColorTemperature.

One declaration for the three shapes: a plain light (``BasicAccessory``: On and Brightness from its one entity), a
colour light and a Light from a power switch (``LightModel``: each value row reads its own entity from
``bindings``). On keeps the role ``light`` (the light, or the power), so ``standby``, ``zero_off`` and the
service's unique id resolve to it. Brightness keeps the role ``light`` too (its value mapping and recovery part are
today's) and reads ``brightness_entity``. The colour rows are appended after Brightness, so their instance ids
follow in the order Hue, Saturation, ColorTemperature; none is pushed while On's entity reads off; their recovery is
their live read, so a light in white mode or an off light never faults.

Writes are one ``Joint`` over the five, ``rules.write_light``; the newest colour wins inside the
10 ms gather (``newest_wins``). A colour light's units (``units.py``) reload the entry when its capabilities change
and notify the four values when its colour mode changes; a Light from a power switch has ``PowerOnReread``, which
reads every number again when the power turns on. ``reread`` is not set: it re-reads a number or a select light's
Brightness from the raw state, which carries no ``brightness`` (``hap.py`` ``_part_state``), and moves the frozen
oracle's number and select rows.
"""

from __future__ import annotations

from ...const import CONF_COLOR_TEMPERATURE, CONF_HUE, CONF_LIGHT, CONF_SATURATION
from ...homekit.declaration import ON_OFF, PERCENT, RULE, Declaration, Joint, Row, ServiceDecl
from . import rules
from .units import CapabilityReload, ColourModeNotify, PowerOnReread


def _colour(char, role, read, **kwargs):
    """A colour row: read by a rule from ``bindings[role]``, gated by On's entity, recovered by its live read, written
    by the ``Joint`` only."""
    return Row(char, RULE, "bindings", role, standby=CONF_LIGHT, read=read, validator="_valid_live",
               write=rules.joint_only, **kwargs)


DECLARATION = Declaration(
    type_id="light",
    category="LIGHTBULB",
    services=(
        ServiceDecl(
            "Lightbulb",
            rows=(
                Row("On", ON_OFF, "entity_id", CONF_LIGHT, attr="char_control"),
                # Pushed only while the light is on; 0 turns it off; recovery reads the attribute only on a
                # `light.` source (a scalar source's brightness is its state).
                Row("Brightness", PERCENT, "brightness_entity", CONF_LIGHT, attr="char_brightness",
                    needs="brightness", standby=CONF_LIGHT, zero_off=CONF_LIGHT, seed=100, attribute="brightness",
                    scale=255, recovery_attribute=("light",), numeric=True),
                _colour("Hue", CONF_HUE, rules.read_color, needs="color"),
                # Seeded 75 as HA's bridge does, so a Hue tap before the first colour read sends its colour
                # (``homekit_type_lights.py`` 132-133).
                _colour("Saturation", CONF_SATURATION, rules.read_color, needs="color", seed=75),
                _colour("ColorTemperature", CONF_COLOR_TEMPERATURE, rules.read_color_temperature, needs="color_temp",
                        props=rules.color_temperature_props, seed=rules.color_temperature_seed),
            ),
            primary=True,
            uid=CONF_LIGHT,
            attr="service",
            setter="_set_chars",
        ),
    ),
    off_wins=True,
    # One step over the five: a light's batch with a colour is one call, a switch-powered Light's batch its
    # power then its numbers; a light's batch of On and Brightness only is not taken, so their rows plan today's
    # calls in today's order.
    order=(Joint(rules.CHARS, rules.write_light), "On", "Brightness"),
    # Brightness then On (today's), then colour before colour temperature, as HA's bridge needs for iOS.
    push_order=("Brightness", "On", "Hue", "Saturation", "ColorTemperature"),
    # Writes merged for 10 ms, then one call (HA's ``CHANGE_COALESCE_TIME_WINDOW``).
    gather=0.01,
    # The newest colour wins inside those 10 ms: a colour drops a waiting colour temperature, and the reverse.
    newest_wins=rules.NEWEST_WINS,
    # A colour light only: the reload first (a light that changed its capabilities reads nothing until the
    # entry is rebuilt), then the notify of a changed colour mode; a Light from a power switch only: every
    # number read again when the power turns on.
    behaviours=((CapabilityReload, CONF_LIGHT, "_capability_reload"),
                (ColourModeNotify, CONF_LIGHT, "_colour_mode_notify"),
                (PowerOnReread, CONF_LIGHT, "_power_on_reread")),
)
