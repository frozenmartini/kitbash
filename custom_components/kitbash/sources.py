"""Read what the source entities can do, from live state or the registry.

Registry rows survive the source integration not being loaded yet, so these
work at startup; live state wins when present because it carries attributes
the registry does not keep (a fan's ``percentage_step``).
"""

from __future__ import annotations

from dataclasses import replace

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .controls import SCALAR_DOMAINS, ScalarControl
from .assembly import EntityDescription  # noqa: F401  (stays importable from here)
from .engine.inventory import _friendly_name, describe_entities, device_entity_ids  # noqa: F401  (moved; stays importable from here)
from .model import (
    FAN_DOMAIN,
    NUMBER_DOMAINS,
    SELECT_DOMAIN,
    SENSOR_DOMAIN,
    FanInfo,
    LightInfo,
    NumberInfo,
    SelectInfo,
)

ATTR_SUPPORTED_FEATURES = "supported_features"
ATTR_PRESET_MODES = "preset_modes"
ATTR_PERCENTAGE_STEP = "percentage_step"
ATTR_SUPPORTED_COLOR_MODES = "supported_color_modes"
COLOR_MODE_ONOFF = "onoff"


@callback
def registry_labels(hass: HomeAssistant, entity_ids: list[str]) -> dict[str, str | None]:
    """The label each entity's integration gave it ("Outlet 1"), if any."""
    registry = er.async_get(hass)
    labels: dict[str, str | None] = {}
    for entity_id in entity_ids:
        entry = registry.async_get(entity_id)
        if entry is not None:
            labels[entity_id] = entry.name or entry.original_name
        elif (state := hass.states.get(entity_id)) is not None:
            labels[entity_id] = state.name
    return labels


@callback
def fan_info(hass: HomeAssistant, entity_id: str | None) -> FanInfo:
    """Features, presets and speed step of a fan entity."""
    if not entity_id:
        return FanInfo()
    state = hass.states.get(entity_id)
    entry = er.async_get(hass).async_get(entity_id)
    features = 0
    presets: tuple[str, ...] = ()
    step = 1.0
    if state is not None:
        features = int(state.attributes.get(ATTR_SUPPORTED_FEATURES) or 0)
        presets = tuple(state.attributes.get(ATTR_PRESET_MODES) or ())
        step = float(state.attributes.get(ATTR_PERCENTAGE_STEP) or 1.0)
    elif entry is not None:
        features = int(entry.supported_features or 0)
        presets = tuple((entry.capabilities or {}).get(ATTR_PRESET_MODES) or ())
    return FanInfo(supported_features=features, preset_modes=presets, percentage_step=step)


@callback
def mqtt_speed_range(hass: HomeAssistant, entity_id: str | None) -> tuple[int, int] | None:
    """The payload range an MQTT fan maps its percentages onto (``speed_range_min``/``max``).

    Not in the fan's state: read from the MQTT entity itself, where HA keeps it as
    ``_speed_range``. A private attribute, so anything unexpected gives None and the
    caller shows percentages instead.
    """
    entry = er.async_get(hass).async_get(entity_id) if entity_id else None
    if getattr(entry, "platform", None) != "mqtt":
        return None
    component = hass.data.get(FAN_DOMAIN)
    entity = component.get_entity(entity_id) if hasattr(component, "get_entity") else None
    found = getattr(entity, "_speed_range", None)
    if (isinstance(found, tuple) and len(found) == 2 and all(isinstance(v, int) for v in found)
            and found[0] <= found[1]):
        return found
    return None


@callback
def light_info(hass: HomeAssistant, entity_id: str | None) -> LightInfo:
    """Whether a light entity dims, its colour modes and its kelvin range: from the state, or from the registry's
    capabilities when the state does not carry ``supported_color_modes`` (no state, or a restored ``unavailable``
    one)."""
    if not entity_id:
        return LightInfo()
    if entity_id.split(".", 1)[0] in SCALAR_DOMAINS:
        return LightInfo(brightness=True)
    attrs: dict = {}
    if (state := hass.states.get(entity_id)) is not None and ATTR_SUPPORTED_COLOR_MODES in state.attributes:
        attrs = dict(state.attributes)
    elif (entry := er.async_get(hass).async_get(entity_id)) is not None:
        attrs = dict(entry.capabilities or {})
    modes = tuple(attrs.get(ATTR_SUPPORTED_COLOR_MODES) or ())
    return LightInfo(brightness=any(mode != COLOR_MODE_ONOFF for mode in modes), modes=modes,
                     min_kelvin=attrs.get("min_color_temp_kelvin"), max_kelvin=attrs.get("max_color_temp_kelvin"))


ATTR_MIN = "min"
ATTR_MAX = "max"
ATTR_STEP = "step"
ATTR_OPTIONS = "options"
ATTR_UNIT_OF_MEASUREMENT = "unit_of_measurement"
# works_with_alexa puts the scale here when Alexa reports a bare "Degrees" and
# the entity therefore carries no unit of its own.
ATTR_REPORTED_UNIT = "reported_unit"


@callback
def number_info(hass: HomeAssistant, entity_id: str | None, mapping: dict | None = None) -> NumberInfo:
    """Range of a number entity."""
    if not entity_id:
        return NumberInfo()
    attrs: dict = {}
    if (state := hass.states.get(entity_id)) is not None:
        attrs = dict(state.attributes)
    elif (entry := er.async_get(hass).async_get(entity_id)) is not None:
        attrs = dict(entry.capabilities or {})
    unit = attrs.get(ATTR_UNIT_OF_MEASUREMENT) or attrs.get(ATTR_REPORTED_UNIT)
    if entity_id.startswith("select."):
        control = ScalarControl.from_attributes("select", attrs)
        info = NumberInfo(control.minimum, control.maximum, control.step, str(unit) if unit else None)
        return _mapped_number(info, mapping)
    try:
        return _mapped_number(NumberInfo(
            minimum=float(attrs.get(ATTR_MIN, 0.0)),
            maximum=float(attrs.get(ATTR_MAX, 100.0)),
            step=float(attrs.get(ATTR_STEP, 1.0)),
            unit=str(unit) if unit else None,
        ), mapping)
    except (TypeError, ValueError):
        return NumberInfo()


def _mapped_number(info: NumberInfo, mapping: dict | None) -> NumberInfo:
    mapping = mapping or {}
    return replace(info, minimum=float(mapping.get("minimum", info.minimum)),
                   maximum=float(mapping.get("maximum", info.maximum)),
                   unit=mapping.get("unit", info.unit), levels=tuple(mapping.get("levels") or ()))


@callback
def mode_options(hass: HomeAssistant, entity_id: str | None) -> tuple[str, ...]:
    """What a mode entity offers: a fan's presets or a select's options."""
    if not entity_id:
        return ()
    if entity_id.startswith(f"{FAN_DOMAIN}."):
        return fan_info(hass, entity_id).preset_modes
    if entity_id.split(".", 1)[0] in NUMBER_DOMAINS:
        info = number_info(hass, entity_id)
        return tuple(f"{value:g}" for value in (info.minimum, info.maximum))
    return select_info(hass, entity_id).options


# --- An entity's label, as the review and its mapping pages show it ----------------
@callback
def entity_label(hass: HomeAssistant, entity_id: str) -> str:
    """'Fan Speed: 0–6 [number.example_fan_speed]' -- name, what it offers, id."""
    domain = entity_id.split(".", 1)[0]
    name = _friendly_name(hass, entity_id)
    detail = domain
    if domain in NUMBER_DOMAINS:
        info = number_info(hass, entity_id)
        detail = f"{info.minimum:g}–{info.maximum:g}"
        if info.step not in (0, 1):
            detail += f" step {info.step:g}"
    elif domain == SELECT_DOMAIN:
        options = select_info(hass, entity_id).options
        detail = " / ".join(options[:4]) + (" / …" if len(options) > 4 else "") if options else "select"
    elif domain == FAN_DOMAIN:
        presets = fan_info(hass, entity_id).preset_modes
        detail = "fan" + (f", presets {' / '.join(presets)}" if presets else "")
    elif domain == SENSOR_DOMAIN:
        if (state := hass.states.get(entity_id)) is not None:
            unit = state.attributes.get("unit_of_measurement")
            detail = f"{state.state} {unit}".strip() if unit else state.state
    return f"{name}: {detail} [{entity_id}]"


@callback
def select_info(hass: HomeAssistant, entity_id: str | None, mapping: dict | None = None) -> SelectInfo:
    """Ordered options of a select entity."""
    if not entity_id:
        return SelectInfo()
    if mapping and mapping.get("levels"):
        return SelectInfo(tuple(mapping["levels"]))
    if mapping and "off" in mapping and "on" in mapping:
        return SelectInfo((mapping["off"], mapping["on"]))
    if (state := hass.states.get(entity_id)) is not None:
        return SelectInfo(tuple(str(o) for o in state.attributes.get(ATTR_OPTIONS) or ()))
    if (entry := er.async_get(hass).async_get(entity_id)) is not None:
        return SelectInfo(tuple(str(o) for o in (entry.capabilities or {}).get(ATTR_OPTIONS) or ()))
    return SelectInfo()
