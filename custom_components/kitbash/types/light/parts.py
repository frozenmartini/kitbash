"""The Light type's parts: its roles, their source domains, and the model build from saved options.

Pure. The setup-time reads (``sources.light_info``, ``sources.number_info``) are the caller's; ``build`` takes their
results.
"""

from __future__ import annotations

import re
from typing import Any

from ...const import (CONF_BRIGHTNESS, CONF_COLOR_TEMPERATURE, CONF_HUE, CONF_LIGHT, CONF_OMIT, CONF_POWER,
                      CONF_SATURATION, KIND_LIGHT)
from ...device import BasicAccessory, LightModel, build_basic
from ...engine.validate import clean_name
from ...model import ModelError
from ..contract import MainPart
from . import rules

# ``light``: a light entity (or a number or a select, saved before); ``power``: a switch or an input_boolean with
# one number per part.
ROLES = (CONF_LIGHT, CONF_POWER, *rules.PARTS)
# The light's own domain, the scalar sources ``device.build_basic`` also takes, and a powered Light's sources.
DOMAINS = {CONF_LIGHT: ("light", "number", "input_number", "select"), CONF_POWER: rules.POWER_DOMAINS,
           **{part: ("number", "input_number") for part in rules.PARTS}}
# A light has no picked values: nothing it writes is chosen by the owner.
PICKED = {}


def build(name: str, options: dict, *, light: Any, numbers: dict | None = None) -> BasicAccessory:
    """The light model; ``light`` is ``light_info(hass, options.get(CONF_LIGHT))``, ``numbers`` each saved part's
    ``number_info`` for a Light from a power switch. A light with no colour mode, or a number or a select, is
    today's ``BasicAccessory``; a colour light and a powered one are a ``LightModel``."""
    omit = options.get(CONF_OMIT) or ()
    if not options.get(CONF_LIGHT) and options.get(CONF_POWER):
        return _powered(name, options, numbers or {}, omit)
    basic = build_basic(KIND_LIGHT, name, options, brightness=light.brightness and "brightness" not in omit)
    modes = tuple(getattr(light, "modes", ()) or ())
    color, color_temp = rules.has_color(modes), rules.has_color_temp(modes)
    if not (color or color_temp) or basic.entity_id.split(".", 1)[0] != "light":
        return basic
    entity = basic.entity_id
    bindings = {CONF_LIGHT: entity, **({CONF_BRIGHTNESS: entity} if basic.brightness else {}),
                **({CONF_HUE: entity, CONF_SATURATION: entity} if color else {}),
                **({CONF_COLOR_TEMPERATURE: entity} if color_temp else {})}
    return LightModel(basic.name, basic.kind, entity, basic.inverted, basic.brightness, bindings=bindings,
                      color=color, color_temp=color_temp, modes=modes,
                      mireds=rules.light_mireds(modes, getattr(light, "min_kelvin", None),
                                                getattr(light, "max_kelvin", None)))


def _entity(options: dict, key: str) -> str:
    """The saved entity of ``key``, refused as ``build_basic`` refuses a source outside its domains."""
    entity = options.get(key)
    if (not isinstance(entity, str) or not re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", entity)
            or entity.split(".", 1)[0] not in DOMAINS[key]):
        raise ModelError("missing_accessory_source", "Choose a source entity for the accessory")
    return entity


def _powered(name: str, options: dict, numbers: dict, omit) -> LightModel:
    """A Light from a power switch: On is the power; each saved part publishes its characteristic."""
    power = _entity(options, CONF_POWER)
    parts = {part: _entity(options, part) for part in rules.PARTS if options.get(part)}
    temperature = CONF_COLOR_TEMPERATURE in parts
    return LightModel(clean_name(name), KIND_LIGHT, power, False,
                      CONF_BRIGHTNESS in parts and "brightness" not in omit,
                      bindings={CONF_LIGHT: power, **parts},
                      color=CONF_HUE in parts or CONF_SATURATION in parts, color_temp=temperature,
                      mireds=rules.number_mireds(numbers.get(CONF_COLOR_TEMPERATURE)) if temperature else None,
                      numbers={part: numbers[part] for part in parts if part in numbers})


# --- the Add flow's pages (moved here from the old Add-flow module) ---

# Page 1: a light entity is the light as it is; a switch or an input_boolean picked under Choose
# entity is the Light's power. Either way page 2 opens (``pages.slots``). A device is listed when it
# has a light; Choose entity lists the three kinds, and a picked one of them is the main as it is.
MAIN = MainPart(role=CONF_LIGHT, domains=("light", "switch", "input_boolean"), noun="light",
                device_filter={"domain": "light"}, suggest_domains=("light",))
# The Add flow's part dropdowns name their kinds in ``PART_DOMAINS``, so Choose entity does not list numbers.
ADD_DOMAINS: dict[str, tuple[str, ...]] = {}
# Page 2's dropdowns: any number or input_number.
PART_DOMAINS = DOMAINS[CONF_BRIGHTNESS]
# Each part's words, and the words a name holding them must not also hold.
NAMES = {
    CONF_BRIGHTNESS: (("brightness",), ("color", "colour")),
    CONF_HUE: (("hue",), ()),
    CONF_SATURATION: (("saturation",), ()),
    CONF_COLOR_TEMPERATURE: (("color temperature", "colour temperature", "color temp", "colour temp"), ()),
}


def is_light(draft: dict[str, Any]) -> bool:
    """A draft whose entity is a light entity: its page 2 is the picture alone, and it is stored as today."""
    return str(draft.get("entity") or "").split(".", 1)[0] == "light"


def new_draft(ctx: Any, entity_id: str, sources: list[str]) -> dict[str, Any]:
    """The light's keys of a new draft. A light entity: dimmable when its state has a colour mode other than on/off. A
    power switch: its device read once, each part found by its words (exactly one candidate, never taken twice,
    never the power); ``sources`` holds each part found, ``options`` the four switches, on where found, and
    ``dimmable`` with Brightness, which the device picture reads."""
    if is_light({"entity": entity_id}):
        modes = ctx.attrs(entity_id).get("supported_color_modes") or []
        return {"options": {"dimmable": True} if any(mode != "onoff" for mode in modes) else {}}
    from ...engine.matching import find_named

    reading = ctx.read(entity_id)
    entities = reading.descriptions if reading else ()
    found: dict[str, str] = {}
    for part in rules.PARTS:
        words, leave_out = NAMES[part]
        # Candidates are counted over the whole device, so two candidates leave the part off whatever an earlier
        # part took; a match an earlier part already took is not taken again.
        match = find_named(entities, words, leave_out, PART_DOMAINS, skip=(entity_id,))
        if match and match not in found.values():
            found[part] = match
    options = {part: part in found for part in rules.PARTS}
    return {"sources": found, "options": {**options, "dimmable": options[CONF_BRIGHTNESS]}}
