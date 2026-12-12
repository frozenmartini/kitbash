"""The Thermostat's read-side rules: pure functions over plain values that ``types/thermostat/homekit.py`` names.

The generic accessory calls each with the model and the values it reads, and pushes what it returns. Each rule
is today's ``ExtendedAccessoryHAP`` line moved (the docstrings name them, at ``public/`` ``1ba329c``). A write rule
(``Row.write``, ``Joint.write``) returns a ``Written``: the ``(domain, service, data, role)`` calls the generic
sends, in order, then the ``(characteristic, value, source, check)`` pushes (or a function giving them, called
once the calls are sent, for pushes that read the state the calls leave); ``None`` writes nothing (no unit
hears ``wrote``). It reads only what the generic passes in: the model, the written value, the service's values
(``shown``) and properties now, a live-state getter (``states``), the live read of a role (``read``), the value
mapping of an entity's role (``mapping``) and the row's owner unit (``owner``).

Pure: nothing here imports Home Assistant or HAP-python.
"""

from __future__ import annotations

import math

from ...const import CONF_LEVELS, CONF_MODE_SELECTS
from ...control import SWITCH_DOMAINS, celsius_to_unit, match_mode, parse_mode_spec, pick_for, temperature_to_celsius
from ...control import plan_level
from ...homekit.declaration import Part, Written
from .dial import resolve_range
from .modes import HVAC_ACTIONS, THERMOSTAT_RELOAD_ATTRS

MODE = "TargetHeatingCoolingState"
HEATING, COOLING = "HeatingThresholdTemperature", "CoolingThresholdTemperature"
TARGET = "TargetTemperature"


def finite(value, factor=1, humidity=False):
    """A finite float (a humidity also within 0-100), else ``None`` (``ExtendedAccessoryHAP._finite``, copied:
    the humidifier keeps its own)."""
    try:
        value = float(value) * factor
    except (TypeError, ValueError, OverflowError):
        return None
    return value if math.isfinite(value) and (not humidity or 0 <= value <= 100) else None


def mode_selects(model):
    """The other mode selects the picked specs name (their bindings are ``mode_selects:<entity_id>``)."""
    prefix = f"{CONF_MODE_SELECTS}:"
    return [entity_id for key, entity_id in model.bindings.items() if key.startswith(prefix)]


# -- reads (``_value``, ``extended_hap.py:205-212, 225-239``) ---------------------------------------------------
def _raw(row, state, scalar):
    """The row's climate attribute on a native domain, else the source's own scalar."""
    if state.entity_id.split(".", 1)[0] in row.native:
        return state.attributes.get(row.attribute)
    return scalar()


def _celsius(model, state, mapping, raw):
    unit = mapping.get("unit") or state.attributes.get("unit_of_measurement") or model.temperature_unit
    return temperature_to_celsius(finite(raw), unit)


def read_mode(model, row, state, scalar, mapping, states):
    """TargetHeatingCoolingState: an Add-flow entry matches its compound modes on the preset and the other mode
    selects; an older entry matches the source's state by name (a number is never a mode source)."""
    domain = state.entity_id.split(".", 1)[0]
    if model.targets:
        selects = {entity_id: states(entity_id) for entity_id in mode_selects(model)}
        return match_mode(model.modes, str(state.state), state.attributes.get("preset_mode"), selects, domain=domain)
    return next((code for raw, code in model.modes if raw == str(state.state)), None)


def read_temperature(model, row, state, scalar, mapping, states):
    """A temperature in °C (CurrentTemperature, a threshold), from its mapping's, the state's or the HA unit."""
    return _celsius(model, state, mapping, _raw(row, state, scalar))


def read_target(model, row, state, scalar, mapping, states):
    """TargetTemperature in °C; a climate with no ``temperature`` shows Heat to in heat, Cool to in cool, and
    otherwise the middle of its range."""
    raw = _raw(row, state, scalar)
    if state.entity_id.split(".", 1)[0] == "climate" and raw is None:
        attrs = state.attributes
        lower, upper = finite(attrs.get("target_temp_low")), finite(attrs.get("target_temp_high"))
        raw = (lower if state.state == "heat" else upper if state.state == "cool"
               else (lower + upper) / 2 if lower is not None and upper is not None else None)
    return _celsius(model, state, mapping, raw)


def read_humidity(model, row, state, scalar, mapping, states):
    """A relative humidity, 0-100."""
    return finite(_raw(row, state, scalar), humidity=True)


# -- shape and seeds (``_char`` and ``_configure``, ``extended_hap.py:80-87, 103-131``) ------------------------
def limit_props(model, role, mapping):
    """A setpoint's range in °C from its metadata (10-38 °C when it gives none), on HAP-python's 0.1 grid."""
    meta = model.metadata.get(role, {})
    unit = mapping.get("unit") or meta.get("unit_of_measurement") or model.temperature_unit
    low = meta.get("min_temp", meta.get("min", celsius_to_unit(10, unit)))
    high = meta.get("max_temp", meta.get("max", celsius_to_unit(38, unit)))
    low, high = temperature_to_celsius(low, unit), temperature_to_celsius(high, unit)
    if low is not None and high is not None and low < high:
        return {"minValue": low, "maxValue": high, "minStep": 0.1}
    return None


def target_props(model, role, mapping):
    """TargetTemperature: the dial's own range and step, else the setpoint's limits."""
    return dict(model.dial.properties) if model.dial else limit_props(model, role, mapping)


def threshold_props(model, role, mapping):
    """Heat to / Cool to: Auto's level handles on their split grids; real two markers on a dial placed at
    Add take the dial's range; else the threshold's limits."""
    if model.levels:
        return dict(model.levels.heating_props if role == "heating" else model.levels.cooling_props)
    if model.dial and getattr(model.dial, "placed", False):
        return dict(model.dial.properties)
    return limit_props(model, role, mapping)


def mode_values(model):
    """TargetHeatingCoolingState's values: each mode's code, by its source value."""
    return {raw: code for raw, code in model.modes}


def target_seed(model):
    """20 °C, on the dial's grid when there is one (the grid starts at its ``low_c``)."""
    return model.dial.snap(20) if model.dial else 20


def display_units(model):
    """TemperatureDisplayUnits: 1 for °F, else 0."""
    return int(model.temperature_unit == "°F")


def as_given(value):
    return value


def dial_grid(model):
    """The dial follows the device in every mode, on its own grid (HAP-python's set_value snaps from 0)."""
    return model.dial.snap if model.dial else None


def level_grid(model):
    """The level handles sit on their split grids, seeded as they are."""
    return as_given if model.levels else None


# -- the derived current state (``_update_from_state``, ``extended_hap.py:298-319``) -----------------------------
def reads_target(model):
    """No reading picked on a device not from a climate, so the reading is the target: a switch's power
    (``reading_fallback``), or any other source on a dial placed at Add."""
    if model.reading_fallback:
        return True
    source = str(model.bindings.get("hvac_mode") or "").split(".", 1)[0]
    temperature = model.bindings.get("temperature")
    return bool(getattr(model.dial, "placed", False) and source not in ("", "climate")
                and not model.bindings.get("thermostat")
                and temperature is not None and temperature == model.bindings.get("setpoint"))


def doing(mode, action, levels, reading_is_target, reading, low, high):
    """What the thermostat is doing, as CurrentHeatingCoolingState (0 at rest or Off, 1 Heating, 2 Cooling), in this
    order: Off when the mode is; what the climate says it is doing (``action``, its ``hvac_action``); Heating while
    Auto is levels; Heating in Heat and Cooling in Cool when the reading is the target; else the reading
    against ``low`` (Heating) and ``high`` (Cooling). ``mode`` is HomeKit's code (0 Off, 1 Heat, 2 Cool, 3 Auto).

    The one decision behind both the accessory's own state (``current_state``) and the summary picture's coloured
    reading, so the two cannot drift apart; each caller says which action, reading and bounds apply."""
    if not mode:
        return 0
    if action in HVAC_ACTIONS:
        return HVAC_ACTIONS[action]
    if mode == 3 and levels:
        return 1  # as the Auto speed dummy: the heater runs at its level, with or without a reading
    if reading_is_target:
        # No reading picked, so the reading is the dial: Heating whenever Heat, Cooling whenever Cool.
        return 1 if mode == 1 else 2 if mode == 2 else 0
    if reading is None:
        return 0
    return (1 if mode in (1, 3) and low is not None and reading < low else
            2 if mode in (2, 3) and high is not None and reading > high else 0)


def current_state(model, values, states):
    """CurrentHeatingCoolingState, by ``doing``: the climate's ``hvac_action`` whatever its mode; the reading against
    the target (Auto with handles: against each handle)."""
    mode = values[MODE]
    if not mode:
        return 0
    climate = model.bindings.get("thermostat")
    native = states(climate) if climate else None
    action = native.attributes.get("hvac_action") if native else None
    auto = model.targets.get(3)
    # Auto on the dial has no thresholds: both sides compare TargetTemperature.
    thresholds = mode == 3 and not (auto and auto.kind == "dial")
    low = values.get(HEATING) if thresholds else values["TargetTemperature"]
    high = values.get(COOLING) if thresholds else values["TargetTemperature"]
    return doing(mode, action, bool(auto and auto.kind == "levels"), reads_target(model),
                 values["CurrentTemperature"], low, high)


def current_depends(model):
    """What the current state is computed from: the mode, the reading, the target, and both thresholds when
    both are bound."""
    names = (MODE, "CurrentTemperature", "TargetTemperature")
    if model.bindings.get("heating") and model.bindings.get("cooling"):
        names = (*names, HEATING, COOLING)
    return names


# -- recovery (``recovery_spec``, ``extended_hap.py:249-277``) -------------------------------------------------------
def recovery_parts(model):
    """A mode select (or a power switch's second switch) a spec names is read with the mode (any live state of it is
    a known one); Auto's levels number holds both handles."""
    parts = [Part(entity_id, f"{CONF_MODE_SELECTS}:{entity_id}", (MODE,)) for entity_id in mode_selects(model)]
    if model.levels:
        parts.append(Part(model.levels.entity_id, CONF_LEVELS, (HEATING, COOLING)))
    return tuple(parts)


# -- the capability reload (``_capabilities_changed``, ``extended_hap.py:323-333``) --------------------------------
def capabilities_changed(model, entity_id, attributes):
    """Whether a bound climate's modes or limits differ from those the entry was built with."""
    if not entity_id.startswith("climate."):
        return False
    known = next((model.metadata[role] for role, bound in model.bindings.items()
                  if bound == entity_id and role in model.metadata), None)
    return known is not None and not all(known.get(attr) == attributes.get(attr) for attr in THERMOSTAT_RELOAD_ATTRS)


# -- writes (``_set_chars`` and its helpers, ``extended_hap.py:382-558, 597-603``) -------------------------------
def command(model, role, service, **data):
    """One call to the role's entity, or none when the role is not bound (``_command``, ``:459-462``)."""
    entity_id = model.bindings.get(role)
    return [(entity_id.split(".", 1)[0], service, {"entity_id": entity_id, **data}, role)] if entity_id else []


def on_dial(model, value):
    """A value on the dial's grid, when there is a dial (``_on_dial``, ``:382-383``)."""
    return model.dial.snap(value) if model.dial else float(value)


def mode_command(model, raw, state):
    """A picked mode's calls, in order: the source's own mode, then the preset or the other
    select's option. A select's option alone on a climate turns the climate on first, only when it is off
    (``_mode_command``, ``:385-401``). A switch's plain ``on`` / ``off`` turns it on or off, whatever it reads; its
    compound pick turns it on only when it does not read on (off, unavailable, unknown), then sends the
    other entity's call (``select_option``, or ``turn_on`` / ``turn_off`` for a switch). Returns the calls and the
    parsed spec."""
    domain = state.entity_id.split(".", 1)[0]
    spec = parse_mode_spec(raw, domain=domain)
    calls = []
    if domain == "climate":
        if spec.hvac_mode is not None:
            calls += command(model, "hvac_mode", "set_hvac_mode", hvac_mode=spec.hvac_mode)
        elif state.state == "off":
            calls += command(model, "hvac_mode", "turn_on")
    elif domain in SWITCH_DOMAINS:
        if spec.power is not None:
            if state.state != spec.power:
                calls += command(model, "hvac_mode", "turn_on")
        elif spec.option in ("on", "off"):
            calls += command(model, "hvac_mode", f"turn_{spec.option}")
        else:
            raise ValueError(f"bad mode spec {raw!r}")  # never ``turn_off`` for a form that is not ``off``
    elif spec.select is None:
        calls += command(model, "hvac_mode", "select_option", option=spec.raw)
    if spec.preset is not None:
        calls += command(model, "hvac_mode", "set_preset_mode", preset_mode=spec.preset)
    if spec.select is not None:
        role = f"{CONF_MODE_SELECTS}:{spec.select}"
        if spec.select.split(".", 1)[0] in SWITCH_DOMAINS:
            calls += command(model, role, "turn_on" if spec.option == "on" else "turn_off")
        else:
            calls += command(model, role, "select_option", option=spec.option)
    return calls, spec


def handle_pushes(levels, index, source, check=True):
    """Both handles pushed for a level index (``_push_level``, ``_set_level``)."""
    heating, cooling = levels.handles(index)
    return [(HEATING, heating, source, check), (COOLING, cooling, source, check)]


def live_level(levels, states):
    """The level index the level source's live state is at, or ``None`` (no state, or a state that is not a level;
    ``_level_index``, ``:348-350``): a number's or a select's state, a climate's ``attribute`` (its fan mode) while
    the climate reads at all."""
    state = states(levels.entity_id)
    if state is None:
        return None
    if levels.attribute:
        if state.state in ("unknown", "unavailable"):
            return None
        return levels.index_for(state.attributes.get(levels.attribute))
    return levels.index_for(state.state)


def entered(model, code, spec, shown, states, read, mapping):
    """Entering a mode pushes the device's target for it: on the dial, the climate's target (a range-only
    climate's Heat to in heat, Cool to in cool); as levels, the handles of the number's level. Nothing is sent
    (``_entered``, ``:403-424``; the level's index is the level unit's, set at its ``wrote``)."""
    target = model.targets.get(code)
    if target is None:
        return []
    if target.kind == "levels":
        levels = model.levels
        index = live_level(levels, states) if levels else None
        return [] if index is None else handle_pushes(levels, index, levels.entity_id)
    if target.kind != "dial" or TARGET not in shown:
        return []
    value = read("setpoint")
    state = states(model.bindings["setpoint"]) if model.bindings.get("setpoint") else None
    if (state is not None and state.entity_id.startswith("climate.") and spec.hvac_mode in ("heat", "cool")
            and state.attributes.get("temperature") is None):
        unit = (mapping(state.entity_id, "setpoint").get("unit")
                or state.attributes.get("unit_of_measurement") or model.temperature_unit)
        side = "target_temp_low" if spec.hvac_mode == "heat" else "target_temp_high"
        value = temperature_to_celsius(finite(state.attributes.get(side)), unit)
    if value is None:
        return []
    return [(TARGET, on_dial(model, value), state.entity_id, True)]


def write_mode(model, value, *, shown, states, read, mapping, **_):
    """TargetHeatingCoolingState (``_set_chars``, ``:518-538``): an Add-flow entry sends the picked mode's calls
    and shows the device's target for it; an older one sends the source's own mode. A mode with no pick, or no
    source state, writes nothing. The repeat guard is the mode unit's ``allow``; what was sent, its ``wrote``."""
    target = int(value)
    raw = pick_for(model.modes, target)
    entity_id = model.bindings.get("hvac_mode")
    state = states(entity_id) if entity_id else None
    if raw is None or state is None:
        return None
    if model.targets:
        calls, spec = mode_command(model, raw, state)
        # Read once the calls are sent, as ``_entered`` was: a source that writes its state inside the call shows it.
        # A power switch's pick with an Extra command is sent in order, each call awaited: ``in_order``.
        return Written(calls=calls, pushes=lambda: entered(model, target, spec, shown, states, read, mapping),
                       in_order=spec.power is not None)
    service, data = (("set_hvac_mode", {"hvac_mode": raw}) if state.entity_id.startswith("climate.")
                     else ("select_option", {"option": raw}))
    return Written(calls=command(model, "hvac_mode", service, **data))


def level_index(levels, values, current):
    """The level a handle write lands on (``_set_level``, ``:446-449``): from both handles' written values, the
    one that moved, else ``current`` (0 before any)."""
    return levels.level_from(values.get(HEATING), values.get(COOLING), current or 0)


def ordered_side(attrs, unit, celsius, data):
    """One threshold that would cross the climate's other: both, in order and kept apart, as an inverted pair
    written together is (HA refuses low above high). Otherwise the one side, which ``temperature_command`` pairs with
    the other (``_ordered_side``, ``:497-510``)."""
    (key,) = data
    written_low = key == "target_temp_low"
    other = temperature_to_celsius(attrs.get("target_temp_high" if written_low else "target_temp_low"), unit)
    if other is None or (celsius <= other if written_low else celsius >= other):
        return data
    bounds = {"minimum": temperature_to_celsius(attrs.get("min_temp"), unit),
              "maximum": temperature_to_celsius(attrs.get("max_temp"), unit)}
    low, high = (resolve_range(celsius, other, new_low=celsius, **bounds) if written_low
                 else resolve_range(other, celsius, new_high=celsius, **bounds))
    return {"target_temp_low": celsius_to_unit(low, unit), "target_temp_high": celsius_to_unit(high, unit)}


def temperature_command(model, role, celsius, states, mapping):
    """A setpoint or one threshold, in °C, as the source's calls (``_temperature_command``, ``:464-495``)."""
    entity_id = model.bindings.get(role)
    state = states(entity_id) if entity_id else None
    if state is None:
        return []
    unit = mapping(state.entity_id, role).get("unit") or state.attributes.get("unit_of_measurement") or model.temperature_unit
    value = celsius_to_unit(celsius, unit)
    if not state.entity_id.startswith("climate."):
        return command(model, role, "set_temperature", temperature=value)
    attrs = state.attributes
    features = attrs.get("supported_features") or 0
    range_only = bool(features & 2) and not features & 1
    if role in ("heating", "cooling"):
        # One side; the other is filled below, and ``write_threshold`` replaces it on a pair (HA takes them only
        # together).
        data = {"target_temp_low" if role == "heating" else "target_temp_high": value}
    elif state.state == "heat_cool" or range_only and state.state not in ("heat", "cool"):
        # A single-target climate in heat_cool keeps its plain target; a range moves as a pair.
        data = None if range_only else {"temperature": value}
        low, high = finite(attrs.get("target_temp_low")), finite(attrs.get("target_temp_high"))
        if low is not None and high is not None:
            span = max(0, high - low) / 2
            data = {"target_temp_low": max(attrs.get("min_temp", value - span), value - span),
                    "target_temp_high": min(attrs.get("max_temp", value + span), value + span)}
    elif range_only:
        # No single target: Heat's is Heat to, Cool's is Cool to.
        data = {"target_temp_low" if state.state == "heat" else "target_temp_high": value}
    else:
        data = {"temperature": value}
    if data and len(data) == 1 and next(iter(data)) in ("target_temp_low", "target_temp_high"):
        data = ordered_side(attrs, unit, celsius, data)
        if len(data) == 1:
            # HA takes the two only together: the other side is the climate's own (``write_threshold`` takes it
            # from the other marker instead when both markers are this climate's).
            (other,) = {"target_temp_low", "target_temp_high"} - data.keys()
            if finite(attrs.get(other)) is not None:
                data[other] = attrs[other]
    return command(model, role, "set_temperature", **data) if data else []


def target_commands(model, celsius, states, mapping):
    """The target's calls: the one target number's, in its own unit."""
    return temperature_command(model, "setpoint", celsius, states, mapping)


def write_thresholds(model, values, *, shown, properties, states, owner, **_):
    """Heat to and Cool to written together, before the target (``_set_chars``, ``:539-552``): while Auto is
    levels, the level the handles land on is written to the level source and both handles are pushed back onto
    their grids (``_set_level``, ``:446-457``); a pair on one climate is one call, put in order and kept apart,
    as HA's bridge does, not dropped, and neither side is then written alone."""
    calls, pushes, trace, taken = [], [], [], ()
    shown = dict(shown)
    levels = model.levels
    if levels:
        index = level_index(levels, values, owner.index if owner is not None else None)
        heating, cooling = levels.handles(index)
        trace.append(("level %s: Heat to %s, Cool to %s <- homekit", levels.values[index], heating, cooling))
        entity_id = model.bindings.get(CONF_LEVELS)
        if entity_id:  # the source's own call: a number's value, a select's option, a climate's fan mode
            domain = entity_id.split(".", 1)[0]
            # ``plan_level`` sends a select's option on ``select`` (the Fan's, pinned); an input_select names its own.
            service, field = (("input_select.select_option", "option") if domain == "input_select"
                              else (levels.service, levels.attribute))
            calls.append(plan_level(domain, entity_id, levels.values[index], CONF_LEVELS, service=service,
                                    attribute=field))
        pushes += handle_pushes(levels, index, "HomeKit", check=False)
        shown.update({HEATING: heating, COOLING: cooling})
    if HEATING in values and COOLING in values:
        lower_id, upper_id = model.bindings.get("heating"), model.bindings.get("cooling")
        lower = states(lower_id) if lower_id else None
        upper = states(upper_id) if upper_id else None
        if lower and upper and lower.entity_id == upper.entity_id and lower.entity_id.startswith("climate."):
            unit = lower.attributes.get("unit_of_measurement") or model.temperature_unit
            # An inverted pair is put in order and kept apart, as HA's bridge does, not dropped.
            cool = properties.get(COOLING, {})
            low, high = resolve_range(shown[HEATING], shown[COOLING], values[HEATING], values[COOLING],
                                      cool.get("minValue"), cool.get("maxValue"))
            calls += command(model, "heating", "set_temperature", target_temp_low=celsius_to_unit(low, unit),
                             target_temp_high=celsius_to_unit(high, unit))
            taken = (HEATING, COOLING)
    if not levels and not taken:
        return None
    return Written(calls=calls, pushes=pushes, trace=trace, taken=taken)


def write_target(model, value, *, shown, states, read, mapping, **_):
    """TargetTemperature (``_set_chars``, ``:553-558``; ``_set_dial``, ``:426-444``). On an Add-flow Thermostat:
    clamped to the mode's limit when set, put on the dial's grid, sent, and the value kept
    pushed back; Auto as two handles sends it as the setpoint; Auto as levels sends no temperature (the handles
    send the level), so the device's target is shown. An older entry sends it as the setpoint; with levels, not
    at all."""
    if not model.targets:
        return None if model.levels else Written(calls=target_commands(model, value, states, mapping))
    target = model.targets.get(shown.get(MODE))
    if target is not None and target.kind == "two_dials":
        return Written(calls=target_commands(model, value, states, mapping))
    if target is not None and target.kind == "levels":
        reading = read("setpoint")
        return Written(pushes=[] if reading is None else
                       [(TARGET, on_dial(model, reading), model.bindings["setpoint"], False)])
    placed = (target.clamp(on_dial(model, target.clamp(value))) if target is not None
              else on_dial(model, value))  # clamp again: an off-grid limit must not be snapped past
    return Written(calls=target_commands(model, placed, states, mapping),
                   pushes=[(TARGET, placed, "HomeKit", False)],
                   trace=[("dial %s -> %s <- homekit", value, placed)])


def write_threshold(model, value, *, row, shown, properties, states, mapping, **_):
    """One threshold alone (``_set_chars``, ``:553-558``): sent on its own role, unless Auto is levels (then the
    handles wrote the level). On a climate, ``set_temperature`` carries both sides: when both markers are that
    climate's, the other side is the other marker's value now, put in order as a pair written together is (HA's
    ``_dual_setpoint_params``); otherwise the climate's own other attribute (``temperature_command``). A number keeps
    its one call."""
    if model.levels:
        return None
    calls = temperature_command(model, row.role, value, states, mapping)
    sides = {"target_temp_low", "target_temp_high"}
    written = "target_temp_low" if row.role == "heating" else "target_temp_high"
    for _, service, data, _ in calls:
        if service != "set_temperature" or not sides & data.keys():
            continue
        state = states(data["entity_id"])
        pair = model.bindings.get("heating") == model.bindings.get("cooling") == data["entity_id"]
        if pair and shown.get(HEATING) is not None and shown.get(COOLING) is not None:
            unit = (mapping(state.entity_id, row.role).get("unit") or state.attributes.get("unit_of_measurement")
                    or model.temperature_unit)
            cool = properties.get(COOLING, {})
            low, high = resolve_range(shown[HEATING], shown[COOLING],
                                      value if written == "target_temp_low" else None,
                                      value if written == "target_temp_high" else None,
                                      cool.get("minValue"), cool.get("maxValue"))
            data.update(target_temp_low=celsius_to_unit(low, unit), target_temp_high=celsius_to_unit(high, unit))
    return Written(calls=calls)


def write_humidity(model, value, *, states, **_):
    """TargetRelativeHumidity (``_set_chars``, ``:597-603``): a climate's clamped, rounded ``set_humidity``, else
    the source's ``set_value``."""
    entity_id = model.bindings.get("humidity_target")
    state = states(entity_id) if entity_id else None
    if state and state.entity_id.startswith("climate."):
        low, high = state.attributes.get("min_humidity", 0), state.attributes.get("max_humidity", 100)
        return Written(calls=command(model, "humidity_target", "set_humidity",
                                     humidity=max(low, min(high, round(value)))))
    return Written(calls=command(model, "humidity_target", "set_value", value=value))


def no_write(model, value, **_):
    """A row the Home app's write does nothing to (TemperatureDisplayUnits, a reading): ``_set_chars`` had no
    branch for it."""
    return None
