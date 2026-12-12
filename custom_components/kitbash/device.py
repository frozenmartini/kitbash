"""Device drafts and part models, independent of Home Assistant and HAP."""

from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

from .assembly import clean_mappings
from .const import (
    BASIC_KINDS,
    CONF_BRIGHTNESS,
    CONF_CONTACT,
    CONF_CONTACT_INVERTED,
    CONF_LIGHT,
    CONF_NAMED_SPEEDS,
    CONF_OFF,
    CONF_OPTION,
    CONF_POWER,
    CONF_TEMPERATURE,
    KIND_CONTACT_SENSOR,
    KIND_LIGHT,
    KIND_OUTLET,
    KIND_SWITCH,
    KIND_TEMPERATURE_SENSOR,
    MOMENTARY_DOMAINS,
    PRESET_DOMAINS,
)
from .model import ModelError
from .engine.validate import clean_name, validate_device  # noqa: F401  (re-export)


def component_options(kind: str, options: dict) -> dict:
    """Keep intrinsic profile services; optional peers are explicit components."""
    result = deepcopy(options)
    removed = {
        "fan": (CONF_TEMPERATURE, CONF_LIGHT, CONF_NAMED_SPEEDS),
    }.get(kind, ())
    for key in removed:
        result.pop(key, None)
    result["value_mappings"] = clean_mappings(kind, result)
    return result


@dataclass(frozen=True)
class BasicAccessory:
    """A one-entity accessory. A preset switch (a Switch or Outlet over one option of a dropdown or one preset of a
    climate or a fan, Plan D) carries ``option``, the option its On selects, and what its Off sends: ``off_option`` (an
    option of the same list), ``off_mode`` (a climate's "Back to regular mode": its current mode sent again) or
    ``off_speed`` (a fan's "Back to regular speed": its last speed with no preset, else the lowest)."""

    name: str
    kind: str
    entity_id: str
    inverted: bool = False
    brightness: bool = False
    option: str | None = None
    off_option: str | None = None
    off_mode: bool = False
    off_speed: bool = False

    @property
    def entity_ids(self) -> tuple[str, ...]:
        return (self.entity_id,)

    @property
    def brightness_entity(self) -> str:
        """The entity a Light's Brightness reads and writes: its own entity."""
        return self.entity_id


@dataclass(frozen=True)
class LightModel(BasicAccessory):
    """A Light with colour, or one from a power switch and numbers; a plain light stays a
    ``BasicAccessory``. ``entity_id`` is On's entity: the light, or the power. ``bindings`` holds each published
    part's entity by role (``light``: On's; ``brightness``, ``hue``, ``saturation``, ``color_temperature``), the
    power first. ``color`` publishes Hue and Saturation, ``color_temp`` ColorTemperature (a part not bound is not
    published). ``modes``: a light entity's ``supported_color_modes``. ``mireds``: ColorTemperature's published
    range ``(lowest, highest)``, ``None`` when it is not published. ``numbers``: each number part's range
    (``NumberInfo``) by part."""

    bindings: dict = field(default_factory=dict)
    color: bool = False
    color_temp: bool = False
    modes: tuple[str, ...] = ()
    mireds: tuple[int, int] | None = None
    numbers: dict = field(default_factory=dict)

    @property
    def entity_ids(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(self.bindings.values()))

    @property
    def brightness_entity(self) -> str | None:
        return self.bindings.get(CONF_BRIGHTNESS)


def build_basic(kind: str, name: str, options: dict, *, brightness: bool = False) -> BasicAccessory:
    if kind not in BASIC_KINDS:
        raise ModelError("unsupported_accessory", "Unsupported accessory type")
    if kind == KIND_LIGHT and not options.get(CONF_LIGHT) and options.get(CONF_POWER):
        # A Light from a power switch: the Add flow's save check builds it here.
        from .types.light.parts import build as build_light

        return build_light(name, options, light=None)
    key, native = {
        KIND_SWITCH: (CONF_POWER, ("switch", "input_boolean", *MOMENTARY_DOMAINS)),
        KIND_OUTLET: (CONF_POWER, ("switch", "input_boolean", *MOMENTARY_DOMAINS)),
        KIND_LIGHT: (CONF_LIGHT, ("light",)),
        KIND_TEMPERATURE_SENSOR: (CONF_TEMPERATURE, ("sensor",)),
        KIND_CONTACT_SENSOR: (CONF_CONTACT, ("binary_sensor", "sensor", "input_boolean")),
    }[kind]
    entity = options.get(key)
    if kind in (KIND_SWITCH, KIND_OUTLET) and options.get(CONF_OPTION) is not None:
        return _build_preset(kind, name, entity, options)
    if (not isinstance(entity, str) or not re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", entity)
            or entity.split(".", 1)[0] not in (*native, "number", "input_number", "select")):
        raise ModelError("missing_accessory_source", "Choose a source entity for the accessory")
    return BasicAccessory(clean_name(name), kind, entity,
                          bool(options.get(CONF_CONTACT_INVERTED)), brightness)


def _build_preset(kind: str, name: str, entity: Any, options: dict) -> BasicAccessory:
    """A preset switch: its source a dropdown, a climate or a fan (``PRESET_DOMAINS``), its option a string, and its
    Off ``{"preset": <a string>}``, ``{"mode": true}`` on a climate only or ``{"speed": true}`` on a fan only."""
    option, off = options.get(CONF_OPTION), options.get(CONF_OFF)
    if (not isinstance(entity, str) or not re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", entity)
            or entity.split(".", 1)[0] not in PRESET_DOMAINS or not isinstance(option, str) or not option):
        raise ModelError("missing_accessory_source", "Choose a source entity for the accessory")
    climate = entity.startswith("climate.")
    if isinstance(off, dict) and set(off) == {"mode"} and off["mode"] is True and climate:
        return BasicAccessory(clean_name(name), kind, entity, option=option, off_mode=True)
    if isinstance(off, dict) and set(off) == {"speed"} and off["speed"] is True and entity.startswith("fan."):
        return BasicAccessory(clean_name(name), kind, entity, option=option, off_speed=True)
    if isinstance(off, dict) and set(off) == {"preset"} and isinstance(off["preset"], str) and off["preset"]:
        return BasicAccessory(clean_name(name), kind, entity, option=option, off_option=off["preset"])
    raise ModelError("missing_accessory_source", "Pick what it changes to when a switch turns off")


@dataclass(frozen=True)
class DeviceModel:
    name: str
    primary: str
    parts: tuple[tuple[dict, Any], ...]

    @property
    def entity_ids(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(eid for _, model in self.parts for eid in model.entity_ids))
