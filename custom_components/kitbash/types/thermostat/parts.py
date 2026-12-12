"""The Thermostat type's parts: the saved-options picks, the round-4 build the Add flow saves, the legacy build for
entries saved before it, and ``build``, the thermostat path moved unchanged from ``extended.build_extended`` (that
module was deleted in 0.5.0).

Pure. ``build`` returns a ``ThermostatModel`` (``model.py``), which ``types.type_for`` routes to the generic accessory.
The Add flow's page declarations (``MAIN``, ``PARTS``, ``ADD_DOMAINS``,
``can_fill``, ``new_draft``) follow the build; ``new_draft`` imports its Home Assistant reads inside the function.
"""

from __future__ import annotations

import math
from copy import deepcopy
from dataclasses import dataclass
from typing import Any

from ...assembly import mapping_for
from ...const import (
    CONF_EACH_MODE,
    CONF_LEVELS,
    CONF_MODE_SELECTS,
    CONF_OMIT,
    EXTENDED_FIELDS,
    EXTENDED_NATIVE_DOMAINS,
)
from ...control import _ENTITY_ID, SCALAR_DOMAINS, SWITCH_DOMAINS, parse_mode_spec, to_celsius_exact
from ...device import clean_name
from ...engine.matching import LEVEL_DOMAINS, MODE_SELECT_DOMAINS, level_values, mode_options
from ...model import ModelError
from .dial import DialSpec, ModeTarget, dial_props
from .levels import level_handles
from ...engine.matching import device_name, find_level_sources
from .model import ThermostatModel
from .modes import MODE_CODES, MODE_WORDS, TARGET_KINDS
from ...const import CONF_COOLING, CONF_HEATING, CONF_SETPOINT, CONF_TEMPERATURE, CONF_THERMOSTAT
from ..contract import MainPart
from ...control import POWER_PAIR_DOMAINS


# What ``build`` takes as the mode source: the climate (``const.EXTENDED_NATIVE_DOMAINS``, which also feeds the
# builder's pickers and stays as it is) and a switch as power; a select is added where it is used. A number
# never is: the owner never made the number-values rule, and a saved one does not load (``NO_MODE_SOURCE``).
MODE_SOURCE_DOMAINS = (*EXTENDED_NATIVE_DOMAINS["thermostat"]["hvac_mode"], *SWITCH_DOMAINS)
NO_MODE_SOURCE = "no_mode_source"


def _picked_specs(options, source_domain):
    """``[(raw, code, ModeSpec), ...]`` for a Thermostat the Add flow saved (``picked_modes_only`` and at least one
    mode picked, every pick a mode spec), in Off/Heat/Cool/Auto order; None for an entry the name-matching path
    reads (saved before ``picked_modes_only``, or an old raw value that is not a spec)."""
    if not options.get("picked_modes_only"):
        return None
    picked = [(str(options[key]), code) for key, code in MODE_CODES if options.get(key) not in (None, "")]
    if not picked:
        return None
    try:
        return [(raw, code, parse_mode_spec(raw, source_domain)) for raw, code in picked]
    except ValueError:
        return None


def _bad_spec():
    return ModelError("bad_mode_spec", "Pick a mode the device offers")


def _number(value):
    """A stored page-3 number, or None; anything else is not a spec this model reads."""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise _bad_spec()
    try:
        value = float(value)
    except (TypeError, ValueError) as err:
        raise _bad_spec() from err
    if not math.isfinite(value):
        raise _bad_spec()
    return value


@dataclass(frozen=True)
class PlacedDial(DialSpec):
    """A dial placed at Add (``each_mode.dial.placed`` is ``True``, written by the new page): real two markers
    take its range, and a device not from a climate with no reading reads its target. An entry saved
    before this step has a plain ``DialSpec``."""

    placed: bool = True


def _dial_placed(options):
    """Whether the saved dial carries the ``placed`` mark."""
    each = options.get(CONF_EACH_MODE)
    dial = each.get("dial") if isinstance(each, dict) else None
    return isinstance(dial, dict) and dial.get("placed") is True


def _thermostat_round4(options, bindings, entities, picked, temperature_unit):
    """Modes, dial, targets and levels of a Thermostat the Add flow saved.
    Every spec is checked against the described entities with the rules the flow offered (``mode_options``)."""
    def attrs_of(entity_id):
        entity = entities.get(entity_id)
        return entity.attributes if entity else {}

    source = bindings["hvac_mode"]
    source_domain = source.split(".", 1)[0]
    codes = [code for _, code, _ in picked]
    if not {1, 2} & set(codes):
        raise ModelError("add_pick_heat_or_cool", "Pick Heat or Cool")
    raws = [raw for raw, _, _ in picked]
    if len(set(raws)) != len(raws):
        raise ModelError("add_same_value", "Use a different value for each mode")

    # The other mode selects a spec names: described, so their options are known and recovery binds them. A power
    # switch's second entity may also be a switch, never the power switch itself.
    power = source_domain in SWITCH_DOMAINS
    mode_selects = options.get(CONF_MODE_SELECTS) or []
    if isinstance(mode_selects, str) or not isinstance(mode_selects, (list, tuple)):
        raise _bad_spec()
    for entity_id in mode_selects:
        if (not isinstance(entity_id, str) or not _ENTITY_ID.fullmatch(entity_id)
                or entity_id.split(".", 1)[0] not in (POWER_PAIR_DOMAINS if power else MODE_SELECT_DOMAINS)
                or entity_id not in entities or power and entity_id == source):
            raise _bad_spec()
    select_options = {eid: list(attrs_of(eid).get("options") or ()) for eid in dict.fromkeys(mode_selects)}
    if power:
        # ``on`` / ``off`` as offered; a compound pick names a described second entity in a state it has, and
        # is not checked against ``mode_options`` (which offers a switch only its two states).
        offered = {option["value"] for option in mode_options(source_domain, attrs_of(source), {}, {})}
        for raw, _, spec in picked:
            if spec.power is None:
                if raw not in offered:
                    raise _bad_spec()
            elif spec.select not in select_options or (
                    spec.select.split(".", 1)[0] in MODE_SELECT_DOMAINS
                    and spec.option not in [str(option) for option in select_options[spec.select]]):
                raise _bad_spec()
    else:
        offered = {option["value"] for option in mode_options(source_domain, attrs_of(source), select_options, {})}
        if any(raw not in offered for raw in raws):
            raise _bad_spec()
    for entity_id in select_options:
        bindings[f"{CONF_MODE_SELECTS}:{entity_id}"] = entity_id

    # The dial, in the target entity's unit as stored, then °C.
    each = options.get(CONF_EACH_MODE)
    if each is None:
        each = {}
    if not isinstance(each, dict):
        raise _bad_spec()

    def entry(key):
        value = each.get(key)
        if value is None:
            return {}
        if not isinstance(value, dict):
            raise _bad_spec()
        return value

    setpoint = bindings["setpoint"]
    target_attrs = attrs_of(setpoint)
    unit = (mapping_for({**options, "setpoint": setpoint}, "setpoint").get("unit")
            or target_attrs.get("unit_of_measurement") or temperature_unit)
    if setpoint.split(".", 1)[0] == "climate":
        own = (target_attrs.get("min_temp"), target_attrs.get("max_temp"), target_attrs.get("target_temp_step"))
    else:
        own = (target_attrs.get("min"), target_attrs.get("max"), target_attrs.get("step"))
    stored = entry("dial")
    low, high = _number(stored.get("low")), _number(stored.get("high"))
    low = _number(own[0]) if low is None else low
    high = _number(own[1]) if high is None else high
    if low is not None and high is not None and low > high:
        raise ModelError("add_low_above_high", "Lowest is above highest")
    dial = None
    if low is not None and high is not None:
        props = dial_props(low, high, own[2], unit)
        dial = (PlacedDial if _dial_placed(options) else DialSpec)(
            to_celsius_exact(low, unit), to_celsius_exact(high, unit), props["minStep"], props)

    def outside(value):
        return value is not None and (low is not None and value < low - 1e-9 or high is not None and value > high + 1e-9)

    targets = {}
    for code in sorted(set(codes) - {0}):
        one = entry(MODE_WORDS[code])
        kind = one.get("target")
        if kind is None:
            # No page 3 for this mode: on the dial; an older entry with both thresholds bound keeps
            # Auto on them (the Add flow omits heating/cooling unless Auto is two handles).
            kind = "two_dials" if code == 3 and bindings.get("heating") and bindings.get("cooling") else "dial"
        if kind not in TARGET_KINDS or (code != 3 and kind != "dial"):
            raise _bad_spec()  # Heat and Cool always send the dial (owner, 2026-11-07)
        limit_low = limit_high = None
        if kind == "dial" and one.get("limit"):
            limit_low, limit_high = _number(one.get("low")), _number(one.get("high"))
            if limit_low is not None and limit_high is not None and limit_low > limit_high:
                raise ModelError("add_low_above_high", "Lowest is above highest")
            if outside(limit_low) or outside(limit_high):
                raise ModelError("add_limit_outside_dial", "Keep the limit inside the dial")
        targets[code] = ModeTarget(kind, to_celsius_exact(limit_low, unit), to_celsius_exact(limit_high, unit))

    levels = None
    auto = targets.get(3)
    if auto and auto.kind == "two_dials":
        if not (bindings.get("heating") and bindings.get("cooling")):
            raise ModelError("auto_needs_thresholds", "Auto needs both heating and cooling threshold sources")
    elif auto and each.get("auto") is not None:
        # Auto on the dial or as levels, picked on page 3: no thresholds.
        bindings.pop("heating", None)
        bindings.pop("cooling", None)
    if auto and auto.kind == "levels":
        # The level source: a number exactly as before; a select, or this climate's own id for its fan modes,
        # only as the level finder offers it (named speed or level, 3 to 12 values, no mode word).
        entity_id = options.get(CONF_LEVELS)
        values, source = None, None
        if (isinstance(entity_id, str) and _ENTITY_ID.fullmatch(entity_id)
                and entity_id.split(".", 1)[0] in LEVEL_DOMAINS and entity_id in entities
                and attrs_of(entity_id).get("device_class") != "temperature"):
            found = attrs_of(entity_id)
            values = level_values(found.get("min"), found.get("max"), found.get("step"))
        elif (isinstance(entity_id, str) and entity_id in entities
              and (entity_id.split(".", 1)[0] in MODE_SELECT_DOMAINS or entity_id == bindings.get("thermostat"))):
            source = next((found for found in find_level_sources([entities[entity_id]])
                           if found.entity_id == entity_id and found.kind != "number"), None)
            values = source.values if source else None
        if not values:
            raise ModelError("levels_needs_number", "No level number found on this device")
        levels = level_handles(entity_id, tuple(values), unit=temperature_unit,
                               **({"kind": source.kind, "attribute": source.attribute, "service": source.service}
                                  if source else {}))
        bindings[CONF_LEVELS] = entity_id
    modes = tuple((raw, code) for raw, code, _ in picked)
    return modes, dial, targets, levels


def build(name, options, descriptions=(), *, temperature_unit="°C"):
    """The ``ThermostatModel`` for a Thermostat saved in ``options``: the thermostat path that was
    ``build_extended``'s, in order (validation, bindings, the Add flow's or the legacy branch, ``metadata``)."""
    kind = "thermostat"
    entities = {entity.entity_id: entity for entity in descriptions}
    omit = set(options.get(CONF_OMIT) or ())
    bindings = {key: value for key in EXTENDED_FIELDS[kind] if key not in omit and (value := options.get(key))}
    for key, entity_id in bindings.items():
        allowed = ((*MODE_SOURCE_DOMAINS, "select") if key == "hvac_mode"
                   else (*EXTENDED_NATIVE_DOMAINS[kind][key], *SCALAR_DOMAINS))
        if key == "hvac_mode" and isinstance(entity_id, str) and entity_id.split(".", 1)[0] in LEVEL_DOMAINS:
            raise ModelError(NO_MODE_SOURCE, "Nothing on this device can set its modes")
        if (not isinstance(entity_id, str) or not _ENTITY_ID.fullmatch(entity_id)
                or entity_id.split(".", 1)[0] not in allowed):
            raise ModelError("bad_profile_source", f"Choose a compatible {key} entity")

    def attrs(key):
        entity = entities.get(bindings.get(key))
        return entity.attributes if entity else {}

    def domain(key):
        return bindings.get(key, "").split(".", 1)[0]

    modes = ()
    dial, targets, level_handles = None, {}, None
    climate = bindings.get("thermostat")
    if climate:
        # A climate fills its own parts; explicitly supplied readings/targets
        # remain selectable, without ever changing unsupported HA modes.
        for key in ("hvac_mode", "temperature", "setpoint"):
            bindings.setdefault(key, climate)
        if "heat_cool" in attrs("thermostat").get("hvac_modes", ()):
            for key in ("heating", "cooling"):
                if key not in omit:
                    bindings.setdefault(key, climate)
        for key, attr in (("humidity", "current_humidity"), ("humidity_target", "humidity")):
            if key not in omit and attrs("thermostat").get(attr) is not None:
                bindings.setdefault(key, climate)
    # No reading picked: the target is the reading, for a switch's power; for any other source not from a
    # climate only on an entry the new page saved (its placed dial), so an older one still asks for a reading.
    if ((domain("hvac_mode") in SWITCH_DOMAINS or domain("hvac_mode") not in ("", "climate") and _dial_placed(options))
            and not bindings.get("temperature") and bindings.get("setpoint")):
        bindings["temperature"] = bindings["setpoint"]
    if not all(bindings.get(key) for key in ("hvac_mode", "temperature", "setpoint")):
        raise ModelError("thermostat_needs_parts", "Choose climate, or mode, reading and target sources")
    picked = _picked_specs(options, domain("hvac_mode"))
    if picked is None and domain("hvac_mode") in SWITCH_DOMAINS and options.get("picked_modes_only") and any(
            options.get(key) not in (None, "") for key, _ in MODE_CODES):
        raise _bad_spec()  # a power switch's pick that does not parse: never read by name
    if picked is not None:
        modes, dial, targets, level_handles = _thermostat_round4(options, bindings, entities, picked, temperature_unit)
    else:
        raw_modes = (attrs("hvac_mode").get("hvac_modes", ()) if domain("hvac_mode") == "climate"
                     else attrs("hvac_mode").get("options", ()) if domain("hvac_mode") == "select"
                     else ("0", "1", "2", "3"))
        canonical = {"off": 0, "heat": 1, "heating": 1, "cool": 2, "cooling": 2,
                     "auto": 3, "automatic": 3, "heat_cool": 3, "0": 0, "1": 1, "2": 2, "3": 3}
        choices = [(str(options[key]), code) for key, code in (
            ("mode_off", 0), ("mode_heat", 1), ("mode_cool", 2), ("mode_auto", 3)) if options.get(key) not in (None, "")]
        explicit = dict(choices)
        if len(explicit) != len(choices):
            raise ModelError("unmapped_thermostat_mode", "Use a different source value for each mode")
        picked_only = bool(options.get("picked_modes_only")) and domain("hvac_mode") == "select"
        if picked_only and not any(code in (1, 2) for _, code in choices):
            raise ModelError("unmapped_thermostat_mode", "Pick Heat or Cool")
        picked = tuple(raw for raw, _ in sorted(choices, key=lambda pair: pair[1]))
        if any(raw not in raw_modes for raw in explicit):
            raise ModelError("unmapped_thermostat_mode", "Choose mode values offered by the source")
        if picked_only:
            raw_modes = picked
        # A climate with no Cool shows Fan only (else Dry) as Cool, as HA's bridge does; with Cool they stay out.
        # Which one a device's cool really is belongs to a pick in the flow (owner, 2026-11-05).
        named = {str(raw).strip().casefold().replace(" ", "_"): raw for raw in raw_modes}
        as_cool = (next((named[mode] for mode in ("fan_only", "dry") if mode in named), None)
                   if domain("hvac_mode") == "climate" and "cool" not in named else None)
        resolved = []
        for raw in raw_modes:
            normalized = str(raw).strip().casefold().replace(" ", "_")
            code = explicit.get(str(raw), canonical.get(normalized, 2 if raw == as_cool and as_cool is not None else None))
            if code is None:
                if domain("hvac_mode") == "climate":
                    continue  # Dry/fan-only remain HA modes, and fault HK mode reads.
                raise ModelError("unmapped_thermostat_mode", f"Map thermostat mode {raw!r} explicitly")
            if code == 3 and not (bindings.get("heating") and bindings.get("cooling")):
                if domain("hvac_mode") == "climate":
                    continue
                raise ModelError("auto_needs_thresholds", "Auto needs both heating and cooling threshold sources")
            resolved.append((str(raw), code))
        # Prefer heat_cool over auto when a climate offers both.
        modes = tuple(sorted(resolved, key=lambda pair: pair[0] != "heat_cool"))
        if not modes:
            raise ModelError("unmapped_thermostat_mode", "The mode source has no usable HomeKit modes")
    keys = ("unit_of_measurement", "min", "max", "step", "options", "hvac_modes", "preset_modes",
            "supported_features", "percentage_step", "source_list", "min_temp", "max_temp", "min_humidity", "max_humidity",
            "fan_modes")  # every reload attribute (``THERMOSTAT_RELOAD_ATTRS``), else a climate reloads on each state
    metadata = {key: {attr: deepcopy(value) for attr, value in attrs(key).items() if attr in keys} for key in bindings}
    return ThermostatModel(clean_name(name), kind, bindings, metadata, modes, (), 1, (), temperature_unit, None,
                             dial=dial, targets=targets, levels=level_handles)


# --- the Add flow's pages (moved here from the old Add-flow module) ---

# A thermostat's parts (owner, 2026-11-04 and 2026-11-07): Mode, Temperature, Target and the Auto range
# (heat-to and cool-to, read from the device: Auto's two handles when page 3 picks them) always; Humidity (current
# and target) behind a switch.
HVAC_MODE, HUMIDITY, HUMIDITY_TARGET = "hvac_mode", "humidity", "humidity_target"
PARTS = {HVAC_MODE: None, CONF_TEMPERATURE: None, CONF_SETPOINT: None, CONF_HEATING: None,
         CONF_COOLING: None, HUMIDITY: "humidity", HUMIDITY_TARGET: "humidity"}
# Page 1: a climate is the thermostat, and so is a switch picked as its power (Choose entity lists them; the device
# picker is unchanged). A device is listed when it has a climate or a temperature number.
# The main is found by ``find_main`` (below); a device with no climate, mode select or switch is refused on
# page 1 unless a select named as a mode keeps the old select path (its number holds the place and the model
# refuses it, ``NO_MODE_SOURCE``). A device with two or more climates not used yet draws
# page 1's Climate dropdown (``pick_among``, owner 2026-11-07). A climate is never suggested on the device menu today
# (``suggest_domains`` empty).
MAIN = MainPart(
    role=CONF_THERMOSTAT, domains=("climate", *SWITCH_DOMAINS), noun="thermostat",
    device_filter=[{"domain": "climate"}, {"domain": ["number", "input_number"], "device_class": "temperature"}],
    own_domain="climate", fallback=HVAC_MODE, pick_among=True, suggest_domains=())


def find_main(ctx: Any, entity_ids: list[str], picked: str | None) -> str | None:
    """The accessory's own entity on page 1, by ``prefill.find_shape``, given the one entity
    picked (None for a device): a climate (the one picked, else the only one); else the picked select that can turn
    the device off, or a mode select; else the power switch (``matching.find_power_switch``, the picked switch
    first). A device with switches but no power switch found, picked in Choose device, asks on page 1 first
    (``power_among``); reached another way (another of its entities picked in Choose entity, or every unused switch
    gone) it opens page 2 too (its Off empty), held by its first switch by entity id (a picked switch is always the
    power). A device with neither a climate, a mode select nor a
    switch keeps the old select path (the engine's order: the select matched as the thermostat or its mode, else the
    first named as a mode); with no such select but a number it has no mode source: refused on page 1 with
    ``NO_MODE_SOURCE`` (a ``ModelError`` the engine puts on the field picked). None leaves it to the engine's
    matching: several climates and none picked (the first not used), and a device with neither a select nor a
    number."""
    from ...assembly import suggest_parts
    from ...sources import describe_entities
    from ...tiles import ICON_THERMOSTAT
    from .prefill import POWER, find_shape

    entities = describe_entities(ctx.hass, entity_ids)
    shape = find_shape(entities, picked)
    if shape.kind is None:
        suggested, _ = suggest_parts(ICON_THERMOSTAT, entities)
        found = [suggested.get(CONF_THERMOSTAT), suggested.get(HVAC_MODE),
                 *(eid for eid in entity_ids if fallback_like(ctx, eid))]
        if old := next((eid for eid in found if eid and eid.split(".", 1)[0] not in LEVEL_DOMAINS), None):
            return old
        if any(e.domain in LEVEL_DOMAINS for e in entities):
            raise ModelError(NO_MODE_SOURCE, "Nothing on this device can set its modes")
        return None
    if shape.source or shape.kind != POWER:
        return shape.source
    return min((e.entity_id for e in entities if not e.disabled and e.domain in SWITCH_DOMAINS), default=None)


def power_choices(entities: list[Any]) -> list[str]:
    """Pure: the switches page 1's "Power switch" dropdown offers for a device picked (owner, 2026-11-16), given
    its entities as ``EntityDescription`` rows: every switch and input_boolean not disabled, when the device has no
    climate, no mode select and no power switch found (``prefill.find_shape`` with nothing picked: shape ``power``
    with no source, so two or more switches, none named as the power); else none. A pick is then a switch picked
    on page 1, which is always the power. Written values are picked, never guessed: a wrong power switch would
    switch the wrong thing, so the dropdown is never filled in for the user."""
    from .prefill import POWER, find_shape

    shape = find_shape(entities)
    if shape.kind != POWER or shape.source:
        return []
    return [e.entity_id for e in entities if not e.disabled and e.domain in SWITCH_DOMAINS]


def power_among(ctx: Any, entity_ids: list[str]) -> list[str]:
    """The engine's optional page-1 hook: ``power_choices`` of the device's entities."""
    from ...sources import describe_entities

    return power_choices(describe_entities(ctx.hass, entity_ids))


# What each part's picker offers on the Add flow's pages.
ADD_DOMAINS = {
    HVAC_MODE: ("climate", "select"),  # never a number
    CONF_TEMPERATURE: ("climate", "sensor"),
    CONF_SETPOINT: ("climate", "number", "input_number"),
    CONF_HEATING: ("climate", "number", "input_number"),
    CONF_COOLING: ("climate", "number", "input_number"),
    HUMIDITY: ("climate", "sensor"),
    HUMIDITY_TARGET: ("climate", "number", "input_number"),
}
# Which climate or sensor can fill a thermostat part: the climate's feature, as HA's entity selector filters by it
# and as the climate reports it (bit, attribute), and the sensor's device class.
CLIMATE_FEATURES = {CONF_SETPOINT: ("TARGET_TEMPERATURE", 1, "temperature"),
                    CONF_HEATING: ("TARGET_TEMPERATURE_RANGE", 2, "target_temp_low"),
                    CONF_COOLING: ("TARGET_TEMPERATURE_RANGE", 2, "target_temp_high"),
                    HUMIDITY_TARGET: ("TARGET_HUMIDITY", 4, "humidity")}
CLIMATE_READINGS = {CONF_TEMPERATURE: "current_temperature", HUMIDITY: "current_humidity"}
SENSOR_CLASSES = {CONF_TEMPERATURE: "temperature", HUMIDITY: "humidity"}
# The Home app's four modes, and Auto's targets beyond the dial (page 3).
MODE_KEYS = ("off", "heat", "cool", "auto")
TWO_DIALS, LEVELS = "two_dials", "levels"


def part_filter(part: str) -> list[dict[str, Any]]:
    """What a part's picker lists, as plain data (each dict one ``EntityFilterSelectorConfig``): its other domains,
    a sensor only of its device class, a climate only with the part's feature. The frontend filters by ``filter``
    alone once it is there; Core checks the domain on submit."""
    others = [domain for domain in ADD_DOMAINS[part] if domain not in ("climate", "sensor")]
    found: list[dict[str, Any]] = [{"domain": others}] if others else []
    if part in SENSOR_CLASSES:
        found.append({"domain": "sensor", "device_class": SENSOR_CLASSES[part]})
    if part in CLIMATE_FEATURES:
        found.append({"domain": "climate",
                      "supported_features": [f"climate.ClimateEntityFeature.{CLIMATE_FEATURES[part][0]}"]})
    else:
        found.append({"domain": "climate"})
    return found


def can_fill(ctx: Any, part: str, entity_id: str) -> bool:
    """Whether the entity can fill the part: a climate with the part's feature or reading, a sensor of its device
    class; any other of its domains."""
    domain = entity_id.split(".", 1)[0]
    attrs = ctx.attrs(entity_id)
    if domain == "sensor" and part in SENSOR_CLASSES:
        return attrs.get("device_class") == SENSOR_CLASSES[part]
    if domain == "climate" and part in CLIMATE_FEATURES:
        _, bit, attribute = CLIMATE_FEATURES[part]
        return bool(int(attrs.get("supported_features") or 0) & bit) or attrs.get(attribute) is not None
    if domain == "climate" and part in CLIMATE_READINGS:
        return attrs.get(CLIMATE_READINGS[part]) is not None
    return True


def mode_like(ctx: Any, entity_id: str) -> bool:
    """A select named as a mode, which can be a thermostat's mode source (a number never is)."""
    if entity_id.split(".", 1)[0] != "select":
        return False
    return "mode" in f"{entity_id} {ctx.attrs(entity_id).get('friendly_name') or ''}".casefold()


# ``MAIN.fallback``'s pick when the role matched nothing: the first entity named as a mode.
fallback_like = mode_like


def needs_mode_values(source: str | None) -> bool:
    """Every mode is picked, a climate's too: Off, Heat, Cool and Auto on page 2; a switch's Off and Heat.
    A number is never a mode source."""
    return bool(source) and source.split(".", 1)[0] in ("climate", "select", *SWITCH_DOMAINS)


def not_a_mode_source(source: str | None) -> bool:
    """A number holding the place of a mode source a device does not have: the model refuses it."""
    return bool(source) and source.split(".", 1)[0] in LEVEL_DOMAINS


def switch_power(source: str | None) -> bool:
    """A switch or input_boolean as the thermostat's power: off is Off, on is Heat."""
    return bool(source) and source.split(".", 1)[0] in SWITCH_DOMAINS


def mode_values(draft: dict[str, Any]) -> dict[str, Any]:
    """The picked mode values for the mode source now on, or nothing."""
    source = draft["sources"].get(HVAC_MODE)
    values = draft["values"].get(HVAC_MODE) or {}
    return values if needs_mode_values(source) and values.get("entity_id") == source else {}


def _spec(pick: Any) -> str:
    """A prefilled pick as the options store it: a climate's mode, a select's option, ``off`` / ``on`` /
    ``on|<entity>=<state>`` on a power switch (``control.parse_mode_spec``)."""
    return f"{pick.state}|{pick.extra[0]}={pick.extra[1]}" if pick.extra else pick.state


def _knob(knob: Any) -> dict[str, Any] | None:
    """The Level knob as plain data: its source (``matching.LevelSource``'s fields) and whether its switch opens on."""
    if knob is None:
        return None
    source = knob.source
    return {"entity_id": source.entity_id, "kind": source.kind, "values": list(source.values),
            "labels": list(source.labels), "speed": source.speed, "attribute": source.attribute,
            "service": source.service, "on": knob.on}


def new_draft(ctx: Any, entity_id: str, sources: list[str]) -> dict[str, Any]:
    """The thermostat's keys of a new draft: its climate (or none), each part matched, the climate filling what
    nothing else matched; without a climate its device's name and a "target" number as the Target; the switches
    off; the inventory read once. Then what page 2 opens filled (``prefill.prefill`` over the device, with the
    entity picked on page 1, ``ctx.picked``):

    - ``shape``: ``"climate"``, ``"mode_select"``, ``"power"``, or None (no climate, mode select or switch: the old
      select path, or no mode source, where ``entity_id`` is a number and ``sources["hvac_mode"]`` so the model
      refuses it; nothing below set).
    - ``values["hvac_mode"]``: ``{"entity_id": the mode source, <row>: spec}`` for each row filled (``_spec``); on a
      power-switch device with no power switch found the source is None and nothing is filled. ``sources["hvac_mode"]``
      is the same source (absent when None).
    - ``hidden``: the rows not drawn (sorted); ``knob``: the Level knob (``_knob``) or None; ``auto_kind``:
      ``"two"`` (heat-to and cool-to) or ``"one"``; ``rings``: the parts that open empty (sorted; ``"mode"``,
      ``"target"``, ``"now"``).
    - Not from a climate: ``sources["setpoint"]`` and ``sources["temperature"]`` are prefill's Target and Current
      temperature, each absent when it opens empty (never two)."""
    from ...assembly import suggest_parts
    from ...const import MAX_NAME_LENGTH
    from ...sources import describe_entities
    from ...tiles import ICON_THERMOSTAT, fit
    from .pages import inventory
    from .prefill import CLIMATE, POWER, prefill

    described = describe_entities(ctx.hass, sources)
    suggested, _ = suggest_parts(ICON_THERMOSTAT, described)
    if (found := suggested.get(CONF_THERMOSTAT)) and not found.startswith("climate."):
        # A select named "Thermostat mode" is matched as the thermostat, which leaves every other part
        # blank: it is the mode source, and the parts are matched without it.
        suggested, _ = suggest_parts(ICON_THERMOSTAT, [d for d in described if d.entity_id != found])
        suggested.setdefault(HVAC_MODE, found)
    climate = entity_id if entity_id.startswith("climate.") else suggested.get(CONF_THERMOSTAT)
    climate = climate if climate and climate.startswith("climate.") else None
    device = ctx.device_of(entity_id)
    # The climate the engine settled on is the one prefilled (two climates, none picked: the first not used).
    filled = prefill(described, device_name(device),
                     entity_id if climate == entity_id else getattr(ctx, "picked", None))
    shape = filled.shape
    draft: dict[str, Any] = {"climate": climate, "shape": shape.kind}
    matched = draft["sources"] = {part: suggested[part] for part in PARTS if suggested.get(part)}
    if not climate:
        matched.setdefault(HVAC_MODE, entity_id)  # the accessory's own entity is its mode source
        if switch_power(entity_id) or not_a_mode_source(entity_id):
            # A switch picked as power is the mode source, not a select named Mode; with no mode source the
            # number holding the place is, so the model refuses it whatever else was matched.
            matched[HVAC_MODE] = entity_id
        if shape.kind is not None:  # the shape's source; a power device with no power switch found has none
            matched.pop(HVAC_MODE)
            if shape.source:
                matched[HVAC_MODE] = shape.source
    # The climate fills each part it can that nothing else matched, as the model does.
    for part in PARTS:
        if climate and not matched.get(part) and can_fill(ctx, part, climate):
            matched[part] = climate
    if not climate:  # from parts: its device's name, and its Target Setpoint where nothing matched one
        if device:
            draft["name"] = fit(device_name(device), MAX_NAME_LENGTH)
        # The registry's original name, as ``describe_entities`` read it for each source.
        original = {d.entity_id: d.original_name for d in described}
        if not matched.get(CONF_SETPOINT) and (target := next((
                eid for eid in sources if eid.split(".", 1)[0] in ("number", "input_number")
                and "target" in str(original.get(eid) or "").casefold()), None)):
            matched[CONF_SETPOINT] = target
        if shape.kind is not None:  # Target and Current temperature by prefill's match, never two
            for part, entity in ((CONF_SETPOINT, filled.target), (CONF_TEMPERATURE, filled.current)):
                matched.pop(part, None)
                if entity:
                    matched[part] = entity
    if shape.kind is not None:
        draft["values"] = {HVAC_MODE: {"entity_id": matched.get(HVAC_MODE) if shape.kind != CLIMATE else climate,
                                       **{row: _spec(pick) for row, pick in filled.picks.items()}}}
    draft.update(hidden=sorted(filled.hidden), knob=_knob(filled.knob), auto_kind=filled.auto_kind,
                 rings=sorted(filled.rings))
    draft["options"] = {"humidity": False}  # matched ahead, starting off
    draft["inventory"] = inventory(ctx, matched)
    return draft
