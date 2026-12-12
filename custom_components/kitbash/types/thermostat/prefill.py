"""What the Thermostat's page 2 opens filled: the device's shape and every prefilled pick.

Pure: plain ``EntityDescription`` rows and the device's name in, plain records out; nothing here imports Home Assistant
or HAP-python. The shared finders (the power switch, the Extra command lines, the level sources) are
``engine.matching``'s; what is the Thermostat's own is here: the shape order, the name rule and what opens
filled, the Level knob, Auto's kind and the ring set.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ...engine.matching import (
    AUTO_WORDS as AUTO_STATE_WORDS,  # the mode part's word lists, the engine's; see below
    MANUAL_WORDS as MANUAL_STATE_WORDS,
    MODE_SELECT_DOMAINS,
    NUMBER_DOMAINS,
    POWER_DOMAINS,
    EntityDescription,
    LevelSource,
    accepted,
    clean_label,
    extra_command_lines,
    find_level_sources,
    find_power_switch,
    has_word,
    ranked,
)

OFF, HEAT, COOL, AUTO = "off", "heat", "cool", "auto"
ROWS = (OFF, HEAT, COOL, AUTO)  # page 2's mode rows, in order

CLIMATE, MODE_SELECT, POWER = "climate", "mode_select", "power"

# The words of a mode source's states: exact, any letter case. Auto takes ``heat_cool``, else ``auto``.
ROW_WORDS = {OFF: ("off",), HEAT: ("heat",), COOL: ("cool",), AUTO: ("heat_cool", "auto")}

# The name rule: whole words of the device's name, any letter case, read in this order.
TWO_SIDED_COOL_WORDS = ("ac", "air conditioner")  # two-sided; with no mode select Cool = power on (a reading, not measured)
TWO_SIDED_WORDS = ("hvac", "climate", "heat pump")  # two-sided; nothing prefilled from the name
HEAT_WORDS = ("heat", "heater")  # heating, also beside "fan" ("Fan Heater" is Heat)
COOL_WORDS = ("fan", "cooler")  # cooling
SIDE_AC, SIDE_TWO = "ac", "two"  # name_side's results, beside HEAT and COOL (and None: neither)

# A mode part with a manual and an auto state: a select offering both, or a switch named Auto (on = auto). The two
# word lists, ``AUTO_STATE_WORDS`` and ``MANUAL_STATE_WORDS``, are the engine's, imported back above
# under the names used here.
_AUTO_SWITCH = re.compile(r"(?:fan )?(?:auto|automatic)(?: mode)?")

TWO_MARKERS, ONE_MARKER = "two", "one"  # Auto's kind
RING_MODE, RING_TARGET, RING_NOW = "mode", "target", "now"  # the rings

CLIMATE_RANGE_FEATURE = 2  # ClimateEntityFeature.TARGET_TEMPERATURE_RANGE


@dataclass(frozen=True)
class Shape:
    """The device's mode source: ``kind`` is ``"climate"``, ``"mode_select"``, ``"power"`` or None (nothing
    found); ``source`` its entity, or None (several climates and none picked; switches but no power switch found)."""

    kind: str | None
    source: str | None


@dataclass(frozen=True)
class Pick:
    """One row's prefilled pick: the first dropdown's ``entity_id`` and ``state`` (a climate's mode, a select's
    option, a switch's ``on`` / ``off``) and, on a power-switch device, the Extra command as ``(entity_id, state)``."""

    entity_id: str
    state: str
    extra: tuple[str, str] | None = None


@dataclass(frozen=True)
class LevelKnob:
    """The Level knob's section: its source, and whether its switch opens on."""

    source: LevelSource
    on: bool


@dataclass(frozen=True)
class Prefill:
    """Page 2 as it opens. ``picks``: row → ``Pick`` for each row filled (``off``, ``heat``, ``cool``, ``auto``);
    ``hidden``: the rows not drawn; ``knob``: the Level knob or None; ``auto_kind``: ``"two"`` (heat-to and cool-to)
    or ``"one"``; ``target`` / ``current``: Target and Current temperature (None on a climate, which draws neither,
    or when nothing matched); ``rings``: the parts that open empty (``"mode"``, ``"target"``, ``"now"``)."""

    shape: Shape
    picks: dict = field(default_factory=dict)
    hidden: frozenset = frozenset()
    knob: LevelKnob | None = None
    auto_kind: str = ONE_MARKER
    target: str | None = None
    current: str | None = None
    rings: frozenset = frozenset()


def _domain(entity_id):
    return str(entity_id or "").split(".", 1)[0]


def _words(values):
    return {str(value).strip().casefold() for value in values}


def _option_for(options, words):
    """The first option equal to one of ``words`` (exact, any letter case; ``words`` in order of preference)."""
    for word in words:
        for option in options:
            if str(option).strip().casefold() == word:
                return str(option)
    return None


def _options(entity: EntityDescription):
    return [str(option) for option in entity.attributes.get("options") or ()]


def _holds_off(entity):
    return OFF in _words(_options(entity))


def _holds_heat_or_cool(values):
    return bool(_words(values) & {HEAT, COOL})


def is_mode_select(entity: EntityDescription) -> bool:
    """A select or input_select whose options hold an Off word and a Heat or Cool word (exact, any case)."""
    return entity.domain in MODE_SELECT_DOMAINS and _holds_off(entity) and _holds_heat_or_cool(_options(entity))


def find_shape(entities: list[EntityDescription], picked: str | None = None) -> Shape:
    """The mode source, in this order (the owner's yes): a climate (the one picked, else the
    only one); else the entity picked on page 1 (a switch is the power; a select is the mode source when it holds an
    Off or the device has no power switch, otherwise it is the power-switch device's Extra command); else a select
    holding an Off and a Heat or Cool word (the first by entity id); else the power switch (``find_power_switch``),
    the shape being ``power`` whenever the device has a switch."""
    live = [entity for entity in entities if not entity.disabled]
    climates = sorted(e.entity_id for e in live if e.domain == CLIMATE)
    if climates:
        if picked in climates:
            return Shape(CLIMATE, picked)
        return Shape(CLIMATE, climates[0] if len(climates) == 1 else None)
    by_id = {entity.entity_id: entity for entity in live}
    power = find_power_switch(live)
    if picked and _domain(picked) in POWER_DOMAINS:
        return Shape(POWER, picked)
    if picked in by_id and _domain(picked) in MODE_SELECT_DOMAINS:
        if _holds_off(by_id[picked]) or not power:
            return Shape(MODE_SELECT, picked)
        return Shape(POWER, power)
    if selects := sorted(e.entity_id for e in live if is_mode_select(e)):
        return Shape(MODE_SELECT, selects[0])
    if any(entity.domain in POWER_DOMAINS for entity in live):
        return Shape(POWER, power)
    return Shape(None, None)


def name_side(name) -> str | None:
    """The name rule: whole words of the device's name, any letter case, in order. ``"ac"``: "AC" or
    "air conditioner" (two-sided, Cool = power on); ``"two"``: "HVAC", "climate", "heat pump", or "heater" beside
    "cooler" (two-sided, nothing from the name); ``"heat"``: "heat" or "heater", also beside "fan"; ``"cool"``: "fan"
    or "cooler"; None: neither."""
    name = clean_label(name)
    if has_word(name, TWO_SIDED_COOL_WORDS):
        return SIDE_AC
    if has_word(name, TWO_SIDED_WORDS) or (has_word(name, ("heater",)) and has_word(name, ("cooler",))):
        return SIDE_TWO
    if has_word(name, HEAT_WORDS):
        return HEAT
    if has_word(name, COOL_WORDS):
        return COOL
    return None


def _grouped(lines):
    out = {}
    for entity_id, state, _label in lines:
        out.setdefault(entity_id, []).append(state)
    return out


def _mode_part(candidates, by_id):
    """The one Extra command candidate with an auto and a manual state, as ``(entity_id, auto, manual)``, or None
    (none, or several: not confident)."""
    found = []
    for entity_id, states in candidates.items():
        if _domain(entity_id) in POWER_DOMAINS:
            entity = by_id.get(entity_id)
            labels = (clean_label(entity.original_name), clean_label(entity.name)) if entity else ()
            if any(_AUTO_SWITCH.fullmatch(label) for label in labels):
                found.append((entity_id, "on", "off"))
        elif (auto := _option_for(states, AUTO_STATE_WORDS)) and (manual := _option_for(states, MANUAL_STATE_WORDS)):
            found.append((entity_id, auto, manual))
    return found[0] if len(found) == 1 else None


def _power_picks(entities, by_id, power, device_name, include):
    """For a power-switch device: the picks, the rows not drawn and the Level knob."""
    picks = {OFF: Pick(power, OFF)} if power else {}
    candidates = _grouped(extra_command_lines(entities, power, include))
    side = name_side(device_name)
    selects = [eid for eid, states in candidates.items()
               if _domain(eid) in MODE_SELECT_DOMAINS and _holds_heat_or_cool(states)]
    sided = selects[0] if len(selects) == 1 else None  # a heat / cool select; several: not confident
    sided_words = _words(candidates[sided]) if sided else set()
    opposite = {HEAT: COOL, COOL: HEAT}.get(side)
    certain = opposite is not None and opposite not in sided_words  # one-sided for certain
    hidden = {opposite} if certain else set()
    knob = None
    levels = find_level_sources(entities)
    level_ids = {level.entity_id for level in levels}
    # A mode dropdown: a select named mode, preset or auto that is not itself a level source (a "Speed Mode").
    dropdown = any(_domain(eid) in MODE_SELECT_DOMAINS and eid not in level_ids for eid in candidates)
    if sided:
        for row in (HEAT, COOL, AUTO):
            if power and (option := _option_for(candidates[sided], ROW_WORDS[row])):
                picks[row] = Pick(power, "on", (sided, option))
    elif certain and power:
        part = _mode_part(candidates, by_id)
        if part:
            picks[side] = Pick(power, "on", (part[0], part[1]))
            picks[AUTO] = Pick(power, "on", (part[0], part[2]))
            if levels:
                knob = LevelKnob(levels[0], True)
        else:
            picks[side] = Pick(power, "on")
            if dropdown and levels:  # a mode dropdown whose options are not read: Auto drawn empty, the knob off
                knob = LevelKnob(levels[0], False)
    elif side == SIDE_AC and power:
        picks[COOL] = Pick(power, "on")
    if certain and levels and AUTO not in picks and not dropdown:
        hidden.add(AUTO)  # levels and no mode dropdown: only Off and the one side
    return picks, hidden, knob


def find_target(entities: list[EntityDescription]) -> str | None:
    """Target temperature: the number matched by name for ``setpoint``, else the first number whose original
    name holds "target" (``parts.new_draft``'s fallback); never two."""
    numbers = [entity for entity in entities if entity.domain in NUMBER_DOMAINS]
    if match := accepted(ranked(numbers, "setpoint", NUMBER_DOMAINS)):
        return match.entity_id
    return next((entity.entity_id for entity in sorted(numbers, key=lambda e: e.entity_id)
                 if not entity.disabled and "target" in str(entity.original_name or "").casefold()), None)


def find_current(entities: list[EntityDescription]) -> str | None:
    """Current temperature: the device's temperature sensor, when one is accepted for the ``temperature`` role."""
    match = accepted(ranked(entities, "temperature", ("sensor",)))
    return match.entity_id if match else None


def _two_markers(entities, shape, by_id):
    """A heat-to and a cool-to exist: a climate with a range, or two numbers found by name."""
    if shape.kind == CLIMATE:
        attrs = by_id[shape.source].attributes if shape.source in by_id else {}
        return (int(attrs.get("supported_features") or 0) & CLIMATE_RANGE_FEATURE != 0
                or ("target_temp_low" in attrs and "target_temp_high" in attrs))
    heat = accepted(ranked(entities, "heating", NUMBER_DOMAINS))
    cool = accepted(ranked(entities, "cooling", NUMBER_DOMAINS))
    return bool(heat and cool and heat.entity_id != cool.entity_id)


def ring_set(shape: Shape, picks, hidden, target, current) -> frozenset:
    """``mode`` while a drawn row opens empty; ``target`` and ``now`` when Target or Current temperature opens
    empty, on a device not from a climate (a climate draws neither)."""
    rings = set()
    if any(row not in picks for row in ROWS if row not in hidden):
        rings.add(RING_MODE)
    if shape.kind != CLIMATE:
        if not target:
            rings.add(RING_TARGET)
        if not current:
            rings.add(RING_NOW)
    return frozenset(rings)


def prefill(entities: list[EntityDescription], device_name: str | None, picked: str | None = None) -> Prefill:
    """Page 2 as it opens for one device: ``entities`` are the device's, ``device_name`` its Home Assistant
    name (the name rule reads it), ``picked`` the entity picked on page 1, if any."""
    live = [entity for entity in entities if not entity.disabled]
    by_id = {entity.entity_id: entity for entity in live}
    shape = find_shape(live, picked)
    picks, hidden, knob = {}, set(), None
    source = by_id.get(shape.source)
    if shape.kind == CLIMATE and source:
        modes = [str(mode) for mode in source.attributes.get("hvac_modes") or ()]
        picks = {row: Pick(source.entity_id, option) for row in ROWS
                 if (option := _option_for(modes, ROW_WORDS[row]))}
        sides = _words(modes) & {HEAT, COOL}
        levels = find_level_sources(live)
        if len(sides) == 1 and levels:  # a one-sided climate's level source, drawn with its switch off
            knob = LevelKnob(levels[0], False)
    elif shape.kind == MODE_SELECT and source:
        options = _options(source)
        picks = {row: Pick(source.entity_id, option) for row in ROWS
                 if (option := _option_for(options, ROW_WORDS[row]))}
    elif shape.kind == POWER:
        include = (picked,) if picked in by_id and _domain(picked) in MODE_SELECT_DOMAINS else ()
        picks, hidden, knob = _power_picks(live, by_id, shape.source, device_name, include)
    target = current = None
    if shape.kind != CLIMATE:
        target, current = find_target(live), find_current(live)
    return Prefill(shape, picks, frozenset(hidden), knob,
                   TWO_MARKERS if _two_markers(live, shape, by_id) else ONE_MARKER,
                   target, current, ring_set(shape, picks, hidden, target, current))
