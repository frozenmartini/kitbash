"""The Light type's rules: what a Light publishes, from a light's colour modes or from the parts
saved with a power switch, how Hue, Saturation and ColorTemperature are read, and what one batch writes.

Pure: imports neither Home Assistant nor HAP-python. The numbers' maths is ``control.py``'s. The reads are
``Row.read`` type functions ``(model, row, state, scalar, mapping, states)``; a ``light`` entity is read as HA's
HomeKit bridge reads it (``homekit/type_lights.py`` 244-318, HA 2026.11.1), a number by its own range. ``None``
leaves the characteristic as it is. The write is ``write_light``, the ``Joint`` over the five characteristics; a
``light`` entity is written as the bridge writes it (143-240), a power switch with numbers by ``_write_powered``.
"""

from __future__ import annotations

import math
from typing import Any

from ...const import CONF_BRIGHTNESS, CONF_COLOR_TEMPERATURE, CONF_HUE, CONF_LIGHT, CONF_SATURATION
from ...control import (MIRED_MAX, MIRED_MIN, clamp_value, color_temperature_to_rgbww, kelvin_to_mired, mired_range,
                        mired_to_kelvin, scale_from_range, scale_to_range)
from ...homekit.declaration import Written

# The parts a Light from a power switch saves, one number each, in this order.
PARTS = (CONF_BRIGHTNESS, CONF_HUE, CONF_SATURATION, CONF_COLOR_TEMPERATURE)
# The domains of a Light's power switch.
POWER_DOMAINS = ("switch", "input_boolean")
# The modes that publish Hue and Saturation, and those that publish ColorTemperature.
COLOR_MODES = ("hs", "rgb", "rgbw", "rgbww", "xy")
COLOR_TEMP_MODES = ("color_temp", "rgbw", "rgbww", "white")
# A light's kelvin range when it gives none: the bridge's own defaults (``type_lights.py`` 48-49).
DEFAULT_MIN_KELVIN = 2000
DEFAULT_MAX_KELVIN = 6500
WHITE = "white"
# Each number part's HomeKit scale.
TOPS = {CONF_HUE: 360, CONF_SATURATION: 100}
# The characteristics one batch writes together (the ``Joint``), and each number part's characteristic, in the
# order a switch-powered Light sends them.
ON, BRIGHTNESS, HUE, SATURATION, COLOR_TEMPERATURE = "On", "Brightness", "Hue", "Saturation", "ColorTemperature"
CHARS = (ON, BRIGHTNESS, HUE, SATURATION, COLOR_TEMPERATURE)
PART_CHARS = ((CONF_BRIGHTNESS, BRIGHTNESS), (CONF_HUE, HUE), (CONF_SATURATION, SATURATION),
              (CONF_COLOR_TEMPERATURE, COLOR_TEMPERATURE))
# The newest colour wins inside the gather window: a colour and a colour temperature.
NEWEST_WINS = ((HUE, SATURATION), (COLOR_TEMPERATURE,))


def has_color(modes) -> bool:
    """Hue and Saturation are published."""
    return any(mode in COLOR_MODES for mode in modes or ())


def has_color_temp(modes) -> bool:
    """ColorTemperature is published."""
    return any(mode in COLOR_TEMP_MODES for mode in modes or ())


def light_mireds(modes, min_kelvin: Any, max_kelvin: Any) -> tuple[int, int] | None:
    """ColorTemperature's range for a ``light`` entity: lowest ``floor(1e6 / max kelvin)``, highest
    ``floor(1e6 / min kelvin)`` (6,500 K and 2,000 K when the light gives none); highest = lowest when the light has
    neither ``color_temp`` nor ``rgbww``. ``None`` when ColorTemperature is not published."""
    if not has_color_temp(modes):
        return None
    low, high = (mired_range(DEFAULT_MIN_KELVIN if min_kelvin is None else min_kelvin,
                             DEFAULT_MAX_KELVIN if max_kelvin is None else max_kelvin)
                 or mired_range(DEFAULT_MIN_KELVIN, DEFAULT_MAX_KELVIN))
    if "color_temp" not in modes and "rgbww" not in modes:
        high = low
    return low, high


def number_mireds(info: Any) -> tuple[int, int]:
    """ColorTemperature's range for a kelvin number of range lo to hi: ``max(140, floor(1e6 / hi))`` to
    ``min(500, floor(1e6 / lo))``; 140 to 500 when the range cannot be read."""
    if info is None:
        return MIRED_MIN, MIRED_MAX
    return mired_range(info.minimum, info.maximum, (MIRED_MIN, MIRED_MAX))


def _is_light(state) -> bool:
    return state.entity_id.split(".", 1)[0] == "light"


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _range(model, role: str, state) -> tuple[Any, Any]:
    """A number's own range: its state's ``min`` and ``max`` (as ``recovery.readable`` judges a reading), else
    the range setup read."""
    attrs = state.attributes
    if attrs.get("min") is not None and attrs.get("max") is not None:
        return attrs["min"], attrs["max"]
    info = model.numbers.get(role)
    return (None, None) if info is None else (info.minimum, info.maximum)


def read_color(model, row, state, scalar, mapping, states) -> Any:
    """Hue or Saturation (the row's role). A light: its ``hs_color``, each rounded to a whole number; 0 in
    ``white`` mode; nothing while the attribute is absent (the light is off). A number: its reading by its own
    range on 0-360 (Hue) or 0-100 (Saturation)."""
    if _is_light(state):
        attrs = state.attributes
        if attrs.get("color_mode") == WHITE:
            return 0
        pair = attrs.get("hs_color")
        if not isinstance(pair, (list, tuple)) or len(pair) != 2 or not all(_number(value) for value in pair):
            return None
        return round(pair[0] if row.role == CONF_HUE else pair[1], 0)
    low, high = _range(model, row.role, state)
    return scale_from_range(scalar(), low, high, TOPS[row.role])


def read_color_temperature(model, row, state, scalar, mapping, states) -> Any:
    """ColorTemperature in mireds. A light with ``color_temp``: ``floor(1e6 / color_temp_kelvin)`` while the
    attribute is there; a light in ``white`` mode with no ``color_temp``: the lowest of its range. A number: its
    kelvin as ``floor(1e6 / kelvin)``, clamped to the published range."""
    if _is_light(state):
        if "color_temp" in model.modes:
            kelvin = state.attributes.get("color_temp_kelvin")
            return None if kelvin is None else kelvin_to_mired(kelvin)
        if state.attributes.get("color_mode") == WHITE:
            return model.mireds[0]
        return None
    mireds = kelvin_to_mired(scalar())
    if mireds is None:
        return None
    return int(clamp_value(mireds, *model.mireds))


def capabilities_changed(model, attributes) -> bool:
    """Whether a colour light's ``supported_color_modes``, ``min_color_temp_kelvin`` or ``max_color_temp_kelvin``
    differ from what the model was built with: its modes, and the ColorTemperature range the kelvin
    limits give (the model holds the range as published mireds). Only a state that carries ``supported_color_modes``
    is compared: setup builds from such a state, else from the registry, so another would reload for ever."""
    if "supported_color_modes" not in attributes:
        return False
    modes = tuple(attributes.get("supported_color_modes") or ())
    if modes != tuple(model.modes):
        return True
    return light_mireds(modes, attributes.get("min_color_temp_kelvin"),
                        attributes.get("max_color_temp_kelvin")) != model.mireds


def color_temperature_props(model, role, mapping) -> dict:
    """ColorTemperature's published range."""
    low, high = model.mireds
    return {"minValue": low, "maxValue": high}


def color_temperature_seed(model) -> int:
    """ColorTemperature before the first read: the lowest of its range, as HA's bridge seeds it."""
    return model.mireds[0]


# --- writes ---------------------------------------------------------------------------------------

def write_light(model, values, *, shown, states, **_) -> Written | None:
    """One batch of On, Brightness, Hue, Saturation and ColorTemperature (the ``Joint``; ``values`` are the written
    ones by name). A ``light`` entity's batch with a colour is one call; one with none is ``None``, so On and
    Brightness are planned by their rows as today. A switch-powered Light's batch is always taken.
    A light with no colour mode, a number or a select (today's model, no ``bindings``) is ``None``: today's rows."""
    if getattr(model, "modes", ()):
        return _write_entity(model, values, shown)
    if isinstance(getattr(model, "bindings", None), dict):
        return _write_powered(model, values, states)
    return None


def joint_only(model, value, **_) -> None:
    """A colour row's own write: none. The ``Joint`` (``write_light``) takes every batch holding a colour row, so
    the row is never written at its own place (a row with no rule would be planned as a plain percent)."""
    return None


def _off(values) -> bool:
    """On written false, or Brightness written 0: off wins over the rest of the batch (today's rule)."""
    return (ON in values and not values[ON]) or (BRIGHTNESS in values and values[BRIGHTNESS] == 0)


def _write_entity(model, values, shown) -> Written | None:
    """HA's bridge's ``_async_send_events`` (``type_lights.py`` 161-240), line for line: ``turn_off`` with the entity
    id only; else one ``turn_on`` with ``brightness_pct`` (not with ``rgbw_color`` or ``rgbww_color``) and the colour
    temperature by the light's white channel, else ``hs_color`` with the one not written taken from the value shown."""
    if not any(name in values for name in (HUE, SATURATION, COLOR_TEMPERATURE)):
        return None
    entity = model.entity_id
    taken = tuple(values)
    if _off(values):
        return Written(calls=(("light", "turn_off", {"entity_id": entity}, CONF_LIGHT),), taken=taken)
    data: dict[str, Any] = {"entity_id": entity}
    percent = values.get(BRIGHTNESS)
    if COLOR_TEMPERATURE in values:
        kelvin = mired_to_kelvin(values[COLOR_TEMPERATURE])
        # Brightness 0-255: the batch's, else the one shown (100, Brightness's seed, when it is not published).
        bright = round(((percent or shown.get(BRIGHTNESS, 100)) * 255) / 100)
        if "color_temp" in model.modes:
            data["color_temp_kelvin"] = kelvin
        elif "rgbww" in model.modes:
            lowest, highest = model.mireds
            data["rgbww_color"] = color_temperature_to_rgbww(kelvin, bright, mired_to_kelvin(highest),
                                                             mired_to_kelvin(lowest))
        elif "rgbw" in model.modes:
            data["rgbw_color"] = (0, 0, 0, bright)
        elif WHITE in model.modes:
            data[WHITE] = bright
    else:
        data["hs_color"] = (values.get(HUE, shown.get(HUE)), values.get(SATURATION, shown.get(SATURATION)))
    if percent and "rgbww_color" not in data and "rgbw_color" not in data:
        data["brightness_pct"] = float(percent)
    return Written(calls=(("light", "turn_on", data, CONF_LIGHT),), taken=taken)


def _write_powered(model, values, states) -> Written:
    """Off wins through the power's ``turn_off``; else the power's ``turn_on`` when On is written, or when a part
    is written and the power does not read ``on``, then one ``set_value`` per written part on its own entity,
    in the order Brightness, Hue, Saturation, ColorTemperature, all sent at once. A batch holding a colour and
    a colour temperature writes the colour temperature."""
    power = model.entity_id
    domain = power.split(".", 1)[0]
    taken = tuple(values)
    # Held: On when it is written (its call goes to the power), and each part whose own number gets a call. A part
    # dropped (off wins, the colour temperature wins) or with no target is not held, so the power-on re-read shows
    # its number again.
    if _off(values):
        return Written(calls=((domain, "turn_off", {"entity_id": power}, CONF_LIGHT),), taken=taken,
                       held=(ON,) if ON in values else ())
    parts = [(part, values[char]) for part, char in PART_CHARS if char in values and part in model.bindings
             and not (COLOR_TEMPERATURE in values and char in (HUE, SATURATION))]
    calls = []
    held = [ON] if ON in values else []
    lit = states(power)
    if values.get(ON) or parts and (lit is None or lit.state != "on"):
        calls.append((domain, "turn_on", {"entity_id": power}, CONF_LIGHT))
    for part, written in parts:
        entity = model.bindings[part]
        target = _number_target(model, part, written, states(entity))
        if target is not None:
            calls.append((entity.split(".", 1)[0], "set_value", {"entity_id": entity, "value": target}, part))
            held.append(dict(PART_CHARS)[part])
    return Written(calls=calls, taken=taken, held=tuple(held))


def _number_target(model, part: str, written: Any, state) -> float | None:
    """A part's written value as its number's value: its own range (the live ``min`` and ``max``, else
    setup's) and step, clamped, on the step. ColorTemperature is kelvin ``floor(1e6 / mireds)``."""
    low, high = _range(model, part, state) if state is not None else _setup_range(model, part)
    step = _step(model, part, state)
    if part != CONF_COLOR_TEMPERATURE:
        return scale_to_range(written, low, high, TOPS.get(part, 100), step)
    kelvin = mired_to_kelvin(written)
    try:
        low, high = float(low), float(high)
    except (TypeError, ValueError):
        return None
    if kelvin is None:
        return None
    # A scale as wide as the range maps the kelvin onto itself: clamped to the range and put on its step.
    return scale_to_range(kelvin - low, low, high, high - low, step)


def _setup_range(model, part: str) -> tuple[Any, Any]:
    info = model.numbers.get(part)
    return (None, None) if info is None else (info.minimum, info.maximum)


def _step(model, part: str, state) -> Any:
    """The number's live ``step``, else the one setup read."""
    if state is not None and state.attributes.get("step") is not None:
        return state.attributes["step"]
    info = model.numbers.get(part)
    return None if info is None else info.step
