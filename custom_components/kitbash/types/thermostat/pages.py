"""The Thermostat type's Add-flow page: page 2 (slot ``parts``): what each of the Home app's four
modes sends, the Level knob, the Target and Current temperature, humidity. Next refuses or adds the
accessory: there is no page 3. The dial is placed at Next. The inventory reads the mode source's device
once with ``engine.inventory.read_device`` (through ``ctx.read``). The step shell, the model check and the routing are
the engine's. ``pages.next`` shadows the builtin here: this module calls ``builtins.next``.
"""

from __future__ import annotations

import builtins
from typing import Any

import voluptuous as vol
from homeassistant.helpers.selector import (
    BooleanSelector,
    ConstantSelectorConfig,
    EntityFilterSelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from ...const import (
    CONF_COOLING,
    CONF_EACH_MODE,
    CONF_HEATING,
    CONF_SETPOINT,
    CONF_TEMPERATURE,
)
from ...engine.matching import (
    climate_mode_lines,
    entity_label,
    extra_command_lines,
    find_levels,
    find_mode_selects,
    mode_options as _mode_options,
    select_mode_lines,
    switch_mode_lines,
)
from ...tiles import data_uri
from .dial import dial_kind, place
from .parts import (  # noqa: F401  (public seams of the pages)
    ADD_DOMAINS,
    HUMIDITY,
    HUMIDITY_TARGET,
    HVAC_MODE,
    LEVELS,
    MODE_KEYS,
    TWO_DIALS,
    mode_like,
    mode_values,
    needs_mode_values,
    part_filter,
    switch_power,
)
from .pictures import accessory, fahrenheit, levels_help, levels_picture, scale, view  # noqa: F401  (public seams)

PAGES = ("parts",)  # no page 3: Next adds the accessory
# What Current temperature lists (no device-class filter); with none picked the target is the reading.
READING_DOMAINS = ("sensor", "number", "input_number")
# Page 2: the Extra command under a mode row, the Level knob's section, its switch and (an HA
# without sections) its line, the Target and Current temperature pickers.
EXTRA = "extra"
KNOB = "level_knob"
KNOB_SWITCH = "level_knob_on"
KNOB_LINE = "level_knob_line"
TARGET_FIELD = "target_temperature"
CURRENT_FIELD = "current_temperature"
# Current temperature's default: HA's form draws an optional field's default as the grey text of its empty box. The
# words are in code, not a translation, because a field's default must be a value.
SAME_AS_TARGET = "Same as target temperature"
TARGET_DOMAINS = ("number", "input_number")
SELECT_DOMAINS = ("select", "input_select")
# Next's own refusals, each on the field the user must change.
PICK_HEAT_OR_COOL = "add_pick_heat_or_cool"
SAME_VALUE = "add_same_value"
ONE_ENTITY = "add_one_mode_entity"
NEEDS_EXTRA = "add_needs_extra_command"
EXTRA_IS_KNOB = "add_extra_is_level_knob"


# --- routing ---


def slots(draft: dict[str, Any]) -> tuple[str, ...]:
    """Page 2, the only page (a device with no mode source never gets here: ``parts.find_main`` refuses it on page 1)."""
    return PAGES


def next(page: str, draft: dict[str, Any]) -> str:  # noqa: A001 (the contract's name)
    """Next adds the accessory and shows the device."""
    return "menu"


# --- what the device has (read once, when the accessory starts) ---


def mode_options(ctx: Any, source: str, selects: list[str], reading: Any) -> list[dict[str, str]]:
    """What one HomeKit mode can send from the source, with the other mode selects of its device:
    ``matching.mode_options``, the rules the model checks the picks with. ``reading`` is the
    source's device as ``read_device`` read it; each of ``selects`` is one of its entities. A number is never a mode
    source: its values are not offered."""
    from ...sources import select_info

    domain = source.split(".", 1)[0]
    attrs = ctx.attrs(source)
    if domain in ("select", "input_select"):
        attrs["options"] = list(select_info(ctx.hass, source).options)
    return _mode_options(
        domain, attrs,
        {eid: list(reading.select_options[eid]) for eid in selects},
        {eid: reading.original_names[eid] or reading.names[eid] for eid in selects})


def _option(entity_id: str, state: str, label: str, keyed: bool) -> dict[str, str]:
    """One dropdown option: the value is the state, or ``<entity id>=<state>`` where the list holds several entities
    (a power-switch device's first dropdown, every Extra command)."""
    return {"value": f"{entity_id}={state}" if keyed else str(state), "label": label}


def mode_lines(source: str | None, entities: list[Any], picked: str | None
               ) -> tuple[list[dict[str, str]] | None, list[dict[str, str]]]:
    """Page 2's two dropdown lists from the device's described entities: the first dropdown's (a
    climate's own modes; a mode select's "<entity name>: <option>"; every switch's "<entity name>: on" / ": off"),
    None for any other source; and, on a power-switch device only, the Extra command's ("Mode: Auto", "Auto: on"),
    a select picked on page 1 listed whatever its name (as ``prefill`` does)."""
    domain = source.split(".", 1)[0] if source else ""
    one = builtins.next((entity for entity in entities if entity.entity_id == source), None)
    if domain == "climate" and one:
        return [_option(*line, False) for line in climate_mode_lines(one)], []
    if domain in SELECT_DOMAINS and one:
        return [_option(*line, False) for line in select_mode_lines(one)], []
    if not switch_power(source):
        return None, []
    include = (picked,) if picked and picked.split(".", 1)[0] in SELECT_DOMAINS else ()
    return ([_option(*line, True) for line in switch_mode_lines(entities)],
            [_option(*line, True) for line in extra_command_lines(entities, source, include)])


def inventory(ctx: Any, sources: dict[str, Any]) -> dict[str, Any]:
    """What the device gives the thermostat, read once when the accessory starts: what each mode can send (page 2's
    first dropdown and Extra command lists, and the old one-list ``options``), the other mode selects, humidity and
    a small level number (the old path's; the Level knob is the draft's ``knob``). No "uses" line."""
    from ...sources import describe_entities

    source = sources.get(HVAC_MODE)
    reading = ctx.read(source)
    on_device = list(reading.entity_ids) if reading else []
    described = list(reading.descriptions) if reading else (describe_entities(ctx.hass, [source]) if source else [])
    # A switch as power takes no other mode select and no levels: its picks are on and off.
    scan = bool(source) and not switch_power(source)
    selects = list(find_mode_selects(source, on_device, lambda eid: mode_like(ctx, eid))) if scan else []
    heat, cool = sources.get(CONF_HEATING), sources.get(CONF_COOLING)
    found = find_levels(on_device, ctx.attrs, lambda eid: reading.number_infos.get(eid),
                        exclude=(source, sources.get(CONF_SETPOINT), heat, cool)) if scan else None
    first, extra = mode_lines(source, described, getattr(ctx, "picked", None))
    result: dict[str, Any] = {
        "options": mode_options(ctx, source, selects, reading) if source else [], "selects": selects,
        "first": first, "extra": extra,
        "humidity": bool(sources.get(HUMIDITY) or sources.get(HUMIDITY_TARGET)),
        "levels": {"entity_id": found[0], "values": list(found[1])} if found else None}
    return result


def knob_line(ctx: Any, knob: dict[str, Any]) -> str:
    """The Level knob's generated line, from its level record, never hard-coded and with no emoji:
    "Level knob: <entity name> - <n> speed. [1 Low, 2 Medium, ...]", "levels" when the source's name does not say
    speed; a level whose label is its own number is written once ("[1, 2, 3]")."""
    from ...sources import describe_entities

    described = describe_entities(ctx.hass, [knob["entity_id"]])
    name = entity_label(described[0]) if described else knob["entity_id"]
    items = ", ".join(str(index) if str(label) == str(index) else f"{index} {label}"
                      for index, label in enumerate(knob["labels"], 1))
    return f"Level knob: {name} - {len(knob['values'])} {'speed' if knob['speed'] else 'levels'}. [{items}]"


def _row_pick(value: Any, extra: Any, source: str | None, power: bool) -> tuple[str | None, str]:
    """One submitted row as (the first dropdown's entity, the stored spec): a climate's mode or a select's option as
    it is; on a power-switch device ``<entity id>=<state>`` gives the state, with the Extra command's
    ``<entity id>=<state>`` after a ``|`` (``on|select.x=Auto``)."""
    value = str(value)
    if not power or "=" not in value:
        return source, value
    entity, _, state = value.partition("=")
    return entity, f"{state}|{extra}" if extra else state


def placed_dial(ctx: Any, draft: dict[str, Any]) -> tuple[float, float] | None:
    """The dial's lowest and highest at Add (``dial.place``), in the target's unit: the target's own range, its live
    value, Heat and Cool as picked (``dial.dial_kind``). None with no target, or a target with no range."""
    first = draft["sources"].get(CONF_SETPOINT)
    if not first:
        return None
    low, high, step = scale(ctx, first)
    if low is None or high is None:
        return None
    attrs = ctx.attrs(first)
    if first.startswith("climate."):
        value = attrs.get("temperature")
    else:
        state = ctx.states.get(first)
        value = state.state if state else None
    values = mode_values(draft)
    unit = attrs.get("unit_of_measurement") or str(ctx.hass.config.units.temperature_unit)
    return place([(low, high)], value, unit, dial_kind(values.get("heat"), values.get("cool")), step)


def auto_target(draft: dict[str, Any]) -> str:
    """What Auto sends: the levels with the Level knob's switch on; else two markers where the device has a
    heat-to and a cool-to; else the dial."""
    if (draft.get("knob") or {}).get("on"):
        return LEVELS
    sources = draft["sources"]
    two = draft.get("auto_kind") == "two" and sources.get(CONF_HEATING) and sources.get(CONF_COOLING)
    return TWO_DIALS if two else "dial"


def each_mode(ctx: Any, draft: dict[str, Any]) -> dict[str, Any]:
    """The stored ``each_mode``: the dial placed at Add with the ``placed`` mark, Heat and Cool on the dial with no limit, Auto's target. A saved Thermostat's draft (``options.decode``) carries its saved dial (``kept_dial``):
    while its target entity and the sides picked (``dial.dial_kind`` of Heat and Cool) are the saved ones, the dial is
    the saved lowest and highest, whatever the target reads now; else it is placed as at Add. A draft with no
    ``kept_dial`` is placed as at Add."""
    values = mode_values(draft)
    each: dict[str, Any] = {}
    kept = draft.get("kept_dial")
    if (kept
            and kept["targets"] == [draft["sources"].get(CONF_SETPOINT)]
            and kept["kind"] == dial_kind(values.get("heat"), values.get("cool"))):
        found = (kept["low"], kept["high"])
    else:
        found = placed_dial(ctx, draft)
    if found:
        each["dial"] = {"low": found[0], "high": found[1], "placed": True}
    each.update({mode: {"target": "dial"} for mode in ("heat", "cool") if values.get(mode) is not None})
    if values.get("auto") is not None:
        each["auto"] = {"target": auto_target(draft)}
    return each


# --- a submitted page ---


def mode_errors(ctx: Any, draft: dict[str, Any]) -> dict[str, str]:
    """In this order: Heat or Cool picked; every row's first dropdown on the same entity; no two rows
    the same; a row with the same first pick as one that sends an Extra command sends one from that entity too; an
    Extra command is not the Level knob's source while the knob is used (its switch on and Auto picked)."""
    source = draft["sources"].get(HVAC_MODE)
    if not needs_mode_values(source):
        return {}
    values = mode_values(draft)
    picked = {mode: str(values[mode]) for mode in MODE_KEYS if values.get(mode) is not None}
    field = lambda mode: ctx.value_field(HVAC_MODE, mode)  # noqa: E731
    below = lambda mode: ctx.value_field(HVAC_MODE, f"{mode}_{EXTRA}")  # noqa: E731
    if "heat" not in picked and "cool" not in picked:
        return {field("heat"): PICK_HEAT_OR_COOL}
    entities = values.get("entities") or {}
    first = entities.get(builtins.next(iter(picked)), source)
    for mode in picked:
        if entities.get(mode, source) != first:
            return {field(mode): ONE_ENTITY}
    seen: set[str] = set()
    for mode, spec in picked.items():
        if spec in seen:
            return {field(mode): SAME_VALUE}
        seen.add(spec)
    if not switch_power(source):  # an Extra command is a power-switch device's only
        return {}
    parts = {mode: spec.partition("|")[::2] for mode, spec in picked.items()}  # (first pick, Extra command)
    for mode, (state, extra) in parts.items():
        entity = extra.partition("=")[0]
        for other, (other_state, other_extra) in parts.items():
            if extra and other != mode and other_state == state and other_extra.partition("=")[0] != entity:
                return {below(other): NEEDS_EXTRA}
    knob = draft.get("knob") or {}
    if knob.get("on") and "auto" in picked:
        for mode, (_, extra) in parts.items():
            if extra and extra.partition("=")[0] == knob["entity_id"]:
                return {below(mode): EXTRA_IS_KNOB}
    return {}


def validate(ctx: Any, page: str, draft: dict[str, Any]) -> dict[str, str]:
    """The thermostat's own checks on Next."""
    return mode_errors(ctx, draft)


def apply(ctx: Any, page: str, draft: dict[str, Any], user_input: dict[str, Any]) -> dict[str, str]:
    """Page 2 into the draft (its section's values already at the top level): each drawn row's spec (the first
    dropdown's entity is the mode source), the Level knob's switch, Target and Current temperature (not on a
    climate), humidity, and the dial placed now, at Add; then the thermostat's own checks."""
    inv = draft["inventory"]
    sources = draft["sources"]
    source = sources.get(HVAC_MODE)
    power = switch_power(source)
    hidden = set(draft.get("hidden") or ())
    specs: dict[str, str] = {}
    entities: dict[str, str | None] = {}
    for mode in (mode for mode in MODE_KEYS if mode not in hidden):
        value = user_input.get(ctx.value_field(HVAC_MODE, mode)) or None
        if value is None:
            continue
        extra = (user_input.get(ctx.value_field(HVAC_MODE, f"{mode}_{EXTRA}")) or None) if mode != "off" else None
        entities[mode], specs[mode] = _row_pick(value, extra, source, power)
    if power and entities:
        source = sources[HVAC_MODE] = builtins.next(iter(entities.values()))
    draft["values"][HVAC_MODE] = {"entity_id": source, **specs, **({"entities": entities} if power else {})}
    if knob := draft.get("knob"):
        knob["on"] = bool(user_input.get(KNOB_SWITCH, knob["on"]))
    if not draft.get("climate"):
        # An empty Current temperature arrives as "" (``SameAsTargetSelector``): no reading picked.
        for part, entity in ((CONF_SETPOINT, user_input.get(TARGET_FIELD) or None),
                             (CONF_TEMPERATURE, user_input.get(CURRENT_FIELD) or None)):
            if entity:
                sources[part] = entity
            else:
                sources.pop(part, None)
    each = draft["values"][CONF_EACH_MODE] = each_mode(ctx, draft)
    draft["options"] = {"humidity": inv["humidity"] and bool(user_input.get("humidity")),
                        "auto_range": (each.get("auto") or {}).get("target") == TWO_DIALS}
    return validate(ctx, page, draft)


def errors(ctx: Any, page: str, draft: dict[str, Any], code: str) -> dict[str, str]:
    """A model's refusal on the page's field for the part it names, else at the top: a mode spec on the first mode
    picked, a reading on Current temperature, the levels on the Level knob's switch where it is not in a section (a
    field inside a section is not known to show an error)."""
    values = mode_values(draft)
    keys = {
        "bad_mode_spec": [ctx.value_field(HVAC_MODE, m) for m in MODE_KEYS if values.get(m) is not None],
        "not_a_temperature": [] if draft.get("climate") else [CURRENT_FIELD],
        "levels_needs_number": [KNOB_SWITCH] if draft.get("knob") and ctx.section({}) is None else [],
    }.get(code, [])
    return {keys[0] if keys else "base": code}


# --- the rows ---


def part_filters(part: str) -> list[EntityFilterSelectorConfig]:
    return [EntityFilterSelectorConfig(**spec) for spec in part_filter(part)]


class SameAsTargetSelector(EntitySelector):
    """Current temperature's entity picker. The form sends nothing for an empty field, so HA puts the field's default
    (``SAME_AS_TARGET``) in and validates it: exactly those words give "", no reading picked; every other value is
    checked as HA's entity selector checks it. HA draws a subclass as a plain entity picker."""

    def __call__(self, data: Any) -> Any:
        if data == SAME_AS_TARGET:
            return ""
        return super().__call__(data)


def rows(ctx: Any, page: str, draft: dict[str, Any]) -> tuple[dict[Any, Any], dict[str, Any]]:
    """The page's fields and suggested values."""
    return modes_rows(ctx, draft)


def mode_suggested(source: str | None, spec: Any, keyed: bool) -> tuple[str, str | None]:
    """A stored mode spec as page 2's two dropdowns open on it: the first dropdown's value, and the Extra command's
    (``on|select.x=Auto`` on a power switch gives ``switch.p=on`` and ``select.x=Auto``)."""
    first, _, extra = str(spec).partition("|")
    return (f"{source}={first}" if keyed else first), (extra or None)


def modes_rows(ctx: Any, draft: dict[str, Any]) -> tuple[dict[Any, Any], dict[str, Any]]:
    """Page 2, top to bottom under the picture: Off, Heat, Cool, Auto, each drawn row a dropdown never required
    and opened on what was prefilled (a row the draft hides is not drawn); under Heat, Cool and Auto on a
    power-switch device that has Extra command lines, the Extra command, shown while its row holds a value;
    the Level knob's section where the draft has one (its line and switch unnested on an HA without sections); then,
    on a device not from a climate, a divider, Target temperature (one number) and Current temperature (optional, its
    default ``SAME_AS_TARGET``); humidity where the device has it. No "uses" line, no page 3 switch, no Unit."""
    inv = draft["inventory"]
    source = draft["sources"].get(HVAC_MODE)
    power = switch_power(source)
    first = inv["first"] if inv.get("first") is not None else inv["options"]
    extra = (inv.get("extra") or []) if power else []
    hidden = set(draft.get("hidden") or ())
    stored = mode_values(draft)
    entities = stored.get("entities") or {}  # each row's first entity as submitted (a ``mode_errors`` refusal redraws them)
    fields: dict[Any, Any] = {}
    suggested: dict[str, Any] = {}
    for mode in (mode for mode in MODE_KEYS if mode not in hidden):
        field = ctx.value_field(HVAC_MODE, mode)
        fields[vol.Optional(field)] = SelectSelector(
            SelectSelectorConfig(options=first, mode=SelectSelectorMode.DROPDOWN))
        value, command = (mode_suggested(entities.get(mode, source), stored[mode], power) if stored.get(mode) is not None
                          else (None, None))
        if value is not None:
            suggested[field] = value
        if extra and mode != "off":
            below = ctx.value_field(HVAC_MODE, f"{mode}_{EXTRA}")
            fields[ctx.visible_marker(below, {"field": field, "operator": "exists"})] = SelectSelector(
                SelectSelectorConfig(options=extra, mode=SelectSelectorMode.DROPDOWN))
            if command is not None:
                suggested[below] = command
    if knob := draft.get("knob"):
        inner = {vol.Optional(KNOB_SWITCH, default=bool(knob["on"])): BooleanSelector()}
        box = ctx.section(inner, collapsed=True)
        if box is not None:
            fields[vol.Required(KNOB)] = box
        else:  # an HA without sections: the header's line, then the switch
            fields[vol.Optional(KNOB_LINE)] = ctx.line(knob_line(ctx, knob))
            fields.update(inner)
    if not draft.get("climate"):
        if ctx.modern:  # the 2026.11 frontend has the divider; an older one may not
            fields[vol.Optional("temperature_rule")] = ctx.Divider(ConstantSelectorConfig(value=True))
        fields[vol.Optional(TARGET_FIELD)] = EntitySelector(EntitySelectorConfig(domain=list(TARGET_DOMAINS)))
        if draft["sources"].get(CONF_SETPOINT):
            suggested[TARGET_FIELD] = draft["sources"][CONF_SETPOINT]
        fields[vol.Optional(CURRENT_FIELD, default=SAME_AS_TARGET)] = SameAsTargetSelector(
            EntitySelectorConfig(domain=list(READING_DOMAINS)))
        # None picked: suggested "" so the box opens empty, the default drawn as its grey text.
        suggested[CURRENT_FIELD] = draft["sources"].get(CONF_TEMPERATURE) or ""
    if inv["humidity"]:
        if ctx.modern:
            fields[vol.Optional("humidity_rule")] = ctx.Divider(ConstantSelectorConfig(value=True))
        fields[vol.Optional("humidity", default=bool(draft["options"].get("humidity")))] = BooleanSelector()
    return fields, suggested


def placeholders(ctx: Any, page: str, draft: dict[str, Any]) -> dict[str, str]:
    """The page's name and picture, with the menu open on the modes filled and a ring on each part that opens empty
    (once the engine has marked the draft ``added``, reopened from its row, only the parts its
    ``gone`` lists whose field is still empty: ``"target"`` while there is no Target, ``"now"`` while there is no
    Current temperature, ``"mode"`` as decoded), humidity on where the device has it, and with a
    Level knob its section's header (``level_knob``) and its switch's help picture (``level_knob_picture``). Drawn
    after ``rows``, as today."""
    inv = draft["inventory"]
    shown = ["humidity"] if inv["humidity"] else []
    if draft.get("added"):
        empty = {"target": not draft["sources"].get(CONF_SETPOINT),
                 "now": not draft["sources"].get(CONF_TEMPERATURE), "mode": True}
        marked = {ring for ring in draft.get("gone") or () if empty.get(ring)}
    else:
        marked = set(draft.get("rings") or ())
    found = {"name": draft["name"], "picture": data_uri(accessory(ctx, draft, shown, marked=marked))}
    if knob := draft.get("knob"):  # the section's header and its switch's help
        levels = {**draft, "inventory": {**inv, "levels": {"entity_id": knob["entity_id"],
                                                           "values": list(knob["values"])}}}
        found.update({KNOB: knob_line(ctx, knob), "level_knob_picture": levels_help(ctx, levels, shown)})
    return found
