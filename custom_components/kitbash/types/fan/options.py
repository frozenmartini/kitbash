"""The Fan type's picked value pairs and its stored options.

Pure to import. ``needs_values`` asks Home Assistant for a fan's presets (``sources.mode_options``) when Manual / Auto
comes from a fan, so it, and what calls it, takes the engine context; the read is imported inside the function.
"""

from __future__ import annotations

from typing import Any

from ...const import (
    CONF_AUTO_PRESET,
    CONF_DIRECTION,
    CONF_DIRECTION_REVERSED,
    CONF_MANUAL_PRESET,
    CONF_MODE,
    CONF_OMIT,
    CONF_OSCILLATE,
    CONF_POWER,
    CONF_SOURCE_ENTITIES,
    CONF_SPEED,
    CONF_VALUE_MAPPINGS,
)
from ...control import SCALAR_DOMAINS
from ...device import component_options
from ...engine.matching import plain_option
from ...model import ModelError
from .parts import ADD_DOMAINS, PARTS, PLAIN_WORDS, TWO_STATE, VALUE_KEYS, new_draft


def part_source(draft: dict[str, Any], part: str) -> str | None:
    """The part's entity while the part is on."""
    if part not in PARTS:
        return None
    switch = PARTS[part]
    return draft["sources"].get(part) if switch is None or draft["options"].get(switch) else None


def two_state(part: str, source: str | None) -> tuple[tuple[str, str], ...] | None:
    """A two-state source's pair (switch, helper, the fan's own), labelled; None for any other."""
    return TWO_STATE.get(part, {}).get(source.split(".", 1)[0]) if source else None


def default_values(part: str, source: str | None) -> dict[str, str]:
    """The pair page 3 fills in: a two-state source the usual way round; anything else empty."""
    pair = two_state(part, source)
    return {name: value for name, (value, _) in zip(VALUE_KEYS[part], pair)} if pair else {}


def plain_values(part: str, source: str | None, options) -> dict[str, str]:
    """The part's values that open filled, given the source's options or a fan's presets: a
    two-state source as ``default_values``; a select, or a fan's presets for Manual / Auto, each value on its own when
    exactly one option is its plain word (``PLAIN_WORDS``), never two values equal; anything else (a number) nothing."""
    if part not in VALUE_KEYS or not source:
        return {}
    if two_state(part, source):
        return default_values(part, source)
    domain = source.split(".", 1)[0]
    if domain != "select" and not (domain == "fan" and part == CONF_MODE):
        return {}
    found = {name: plain_option(options, PLAIN_WORDS[part][name]) for name in VALUE_KEYS[part]}
    found = {name: option for name, option in found.items() if option is not None}
    return {} if len(found) == 2 and len(set(found.values())) == 1 else found


def value_options(ctx: Any, part: str, source: str) -> list[str] | None:
    """The values a pair is picked from: a two-state pair, a select's options or a fan's presets; None for a
    number. (Moved here from ``pages.py``, which re-exports it, so ``filled_values`` reads the same options.)"""
    from ...sources import mode_options, select_info

    if pair := two_state(part, source):
        return [value for value, _ in pair]
    if source.split(".", 1)[0] in ("number", "input_number"):
        return None
    return list(mode_options(ctx.hass, source) if part == CONF_MODE else select_info(ctx.hass, source).options)


def filled_values(ctx: Any, part: str, source: str | None) -> dict[str, str]:
    """The part's values that open filled for this entity (``plain_values``), its options read as the value pickers
    read them (``value_options``): a select's options, a fan's presets for Manual / Auto; none for a number."""
    if part not in VALUE_KEYS or not source:
        return {}
    return plain_values(part, source, value_options(ctx, part, source))


def opening_values(ctx: Any, part: str, source: str | None) -> dict[str, Any] | None:
    """The part's pair as the draft holds it when the entity is new to the page: the entity and each value filled or
    None; None for an entity whose values are not picked."""
    if not needs_values(ctx, part, source):
        return None
    filled = filled_values(ctx, part, source)
    return {"entity_id": source, **{name: filled.get(name) for name in VALUE_KEYS[part]}}


def needs_values(ctx: Any, part: str, source: str | None) -> bool:
    """Whether the part's two values are picked for this source (on page 2, which draws them for
    every such source but the fan's own Oscillate and Direction, ``pages.picks_values``; page 3's code reads it too)."""
    if part not in VALUE_KEYS or not source:
        return False
    if two_state(part, source):
        return True
    domain = source.split(".", 1)[0]
    if part == CONF_OSCILLATE:
        return domain in SCALAR_DOMAINS
    if part == CONF_DIRECTION:
        return domain == "select"
    if domain == "select":
        return True
    from ...sources import mode_options

    return domain == "fan" and bool(mode_options(ctx.hass, source))


def manual_optional(part: str, source: str) -> bool:
    """A fan's Manual may stay empty: it then goes back to a set speed (the model's rule)."""
    return part == CONF_MODE and source.startswith("fan.")


def values_for(ctx: Any, draft: dict[str, Any], part: str, source: str | None) -> dict[str, Any]:
    """The picked pair for this source, only while complete and different."""
    values = draft["values"].get(part) or {}
    if not needs_values(ctx, part, source) or values.get("entity_id") != source:
        return {}
    first, second = VALUE_KEYS[part]
    if values.get(first) is None or values.get(first) == values.get(second):
        return {}
    if values.get(second) is None and not manual_optional(part, source):
        return {}
    return values


def values_of(ctx: Any, draft: dict[str, Any], part: str) -> dict[str, Any]:
    """The picked pair of the part's entity while the part is on."""
    return values_for(ctx, draft, part, part_source(draft, part))


def encode(ctx: Any, draft: dict[str, Any]) -> dict[str, Any]:
    """One fan's stored options, as the device builder stores a component's."""
    opts = draft["options"]
    sources = draft["sources"]
    options = {CONF_POWER: draft["entity"], CONF_SOURCE_ENTITIES: list(draft["source_entities"]), CONF_OMIT: []}
    if sources.get(CONF_SPEED):
        options[CONF_SPEED] = sources[CONF_SPEED]
    for part, switch in ((CONF_DIRECTION, "direction"), (CONF_OSCILLATE, "oscillate")):
        if not opts.get(switch):
            options[CONF_OMIT].append(part)  # else a fan entity's own feature fills it in
        elif sources.get(part):
            options[part] = sources[part]
    # The picked pairs, as the builder's value mappings: exactly these values are written and read.
    # A two-state pair left the usual way round needs nothing; a swapped direction is the
    # model's own reversal, a swapped oscillate its mapping.
    mappings = {}
    for part in (CONF_OSCILLATE, CONF_DIRECTION):
        first, second = VALUE_KEYS[part]
        if not (values := values_of(ctx, draft, part)):
            continue
        pair = two_state(part, values["entity_id"])
        if pair and values[first] == pair[0][0]:
            continue
        if pair and part == CONF_DIRECTION:
            options[CONF_DIRECTION_REVERSED] = True
            continue
        mappings[part] = {"entity_id": values["entity_id"], "off": values[first], "on": values[second]}
    if mappings:
        options[CONF_VALUE_MAPPINGS] = mappings
    if opts.get("fan_mode"):
        options[CONF_MODE] = sources.get(CONF_MODE)
        if values := values_of(ctx, draft, CONF_MODE):
            options[CONF_AUTO_PRESET] = values["auto"]
            if values.get("manual") is not None:
                options[CONF_MANUAL_PRESET] = values["manual"]
    return component_options(draft["kind"], options)


def main(options: dict[str, Any]) -> str | None:
    """The fan's own entity, read from its stored options: the ``power``."""
    return options.get(CONF_POWER)


def _refused(why: str) -> ModelError:
    return ModelError("device_no_configure", why)


def _entity(value: Any) -> bool:
    """A stored entity id."""
    return isinstance(value, str) and "." in value


def _check(ctx: Any, options: dict[str, Any]) -> None:
    """Refuses (``device_no_configure``) options ``encode`` would not give back key for key: a key it never writes, a
    value it never writes (a part's entity of a domain its picker never offers, ``parts.ADD_DOMAINS``, among them), or a
    key it always writes missing."""
    if not isinstance(options, dict) or set(options) - {
            CONF_POWER, CONF_SPEED, CONF_OSCILLATE, CONF_DIRECTION, CONF_MODE, CONF_AUTO_PRESET, CONF_MANUAL_PRESET,
            CONF_DIRECTION_REVERSED, CONF_SOURCE_ENTITIES, CONF_OMIT, CONF_VALUE_MAPPINGS}:
        raise _refused("a key the Fan never stores")
    if not _entity(main(options)):
        raise _refused("no power")
    if not all(key in options for key in (CONF_OMIT, CONF_VALUE_MAPPINGS, CONF_SOURCE_ENTITIES)):
        raise _refused("omit, value_mappings or source_entities is missing")
    omit, mappings, listed = options[CONF_OMIT], options[CONF_VALUE_MAPPINGS], options[CONF_SOURCE_ENTITIES]
    if not isinstance(listed, list) or not all(_entity(entity_id) for entity_id in listed):
        raise _refused("source_entities is not a list of entities")
    # ``encode`` writes direction, then oscillate, each at most once
    if not isinstance(omit, list) or omit != [part for part in (CONF_DIRECTION, CONF_OSCILLATE) if part in omit]:
        raise _refused("omit is not what the Fan stores")
    if not isinstance(mappings, dict):
        raise _refused("value_mappings is not a dict")
    if CONF_SPEED in options and not _entity(options[CONF_SPEED]):
        raise _refused("a part holds no entity")
    for part in (CONF_DIRECTION, CONF_OSCILLATE):
        if part in omit and part in options:
            raise _refused("a part is both omitted and stored")
        if part in options and not _entity(options[part]):
            raise _refused("a part holds no entity")
    if CONF_MODE in options and options[CONF_MODE] is not None and not _entity(options[CONF_MODE]):
        raise _refused("the mode holds no entity")
    if any(options.get(part) and options[part].split(".", 1)[0] not in domains  # what the pickers offer
           for part, domains in ADD_DOMAINS.items()):
        raise _refused("a part's entity its picker never offers")
    _check_presets(options)
    if CONF_DIRECTION_REVERSED in options and (
            options[CONF_DIRECTION_REVERSED] is not True or not two_state(CONF_DIRECTION, options.get(CONF_DIRECTION))):
        raise _refused("direction_reversed is not what the Fan stores")
    for part, mapping in mappings.items():
        entity_id = options.get(part)
        if part not in (CONF_OSCILLATE, CONF_DIRECTION) or not entity_id:
            raise _refused("a value mapping for a part with no entity")
        first, second = VALUE_KEYS[part]
        if (not isinstance(mapping, dict) or set(mapping) != {"entity_id", "off", "on"}
                or mapping["entity_id"] != entity_id or mapping["off"] is None or mapping["on"] is None
                or mapping["off"] == mapping["on"] or not needs_values(ctx, part, entity_id)):
            raise _refused("a value mapping the Fan never stores")
        if (pair := two_state(part, entity_id)) and (part == CONF_DIRECTION or mapping["off"] == pair[0][0]):
            raise _refused("a value mapping for a pair the Fan stores another way")


def _check_presets(options: dict[str, Any]) -> None:
    """``auto_preset`` and ``manual_preset`` go with a mode entity, auto first, two different texts."""
    auto, manual = options.get(CONF_AUTO_PRESET), options.get(CONF_MANUAL_PRESET)
    if CONF_AUTO_PRESET not in options:
        if CONF_MANUAL_PRESET in options:
            raise _refused("a manual preset with no auto preset")
        return
    if not options.get(CONF_MODE) or not isinstance(auto, str) or not auto:
        raise _refused("auto_preset is not what the Fan stores")
    if CONF_MANUAL_PRESET in options and (not isinstance(manual, str) or not manual or manual == auto):
        raise _refused("manual_preset is not what the Fan stores")


def decode(ctx: Any, options: dict[str, Any], sources: list[str]) -> dict[str, Any]:
    """A saved Fan's draft keys: ``parts.new_draft`` for the entities the fan's device had
    at Add (the stored ``source_entities``, less any that is gone; ``sources`` is not used), then the saved picks over it,
    so that ``encode`` of the result gives the stored options back, key for key. Never writes into ``options``.

    Speed is its stored entity or none. Oscillate and Direction are off exactly when ``omit`` names them, else on with
    their stored entity, or with none when the options hold no key for it (the fan's own feature then fills it in).
    Manual / Auto is off exactly when the options hold no ``mode``, else on with it (``None`` is on with no entity).
    A part's two values are its value mapping, a swapped Direction pair (``direction_reversed``), the stored presets,
    or for a two-state entity stored with nothing the pair the page opens with. A part off keeps what ``new_draft``
    found, as a part switched off on the page does. A part whose stored entity is gone (``ctx.gone``) is on with no
    entity and no values, and listed in ``gone``.

    Refuses (``device_no_configure``) options holding a key or a value ``encode`` never writes, or lacking a key it
    always writes (``omit``, ``value_mappings``, ``source_entities``), and a stored value or preset that today's
    entity no longer offers in its dropdown."""
    _check(ctx, options)
    entity = main(options)
    omit, mappings = options[CONF_OMIT], options[CONF_VALUE_MAPPINGS]
    kept = [entity_id for entity_id in options[CONF_SOURCE_ENTITIES] if entity_id == entity or not ctx.gone(entity_id)]
    draft = new_draft(ctx, entity, kept)
    picked, values = dict(draft.get("sources") or {}), dict(draft.get("values") or {})
    switches = {"oscillate": CONF_OSCILLATE not in omit, "direction": CONF_DIRECTION not in omit,
                "fan_mode": CONF_MODE in options}
    gone = []
    for part, switch in PARTS.items():
        if switch and not switches[switch]:
            continue
        stored = options.get(part) or None
        values.pop(part, None)
        if stored and ctx.gone(stored):
            picked[part] = None
            gone.append(part)
            continue
        picked[part] = stored
        if not stored or part == CONF_SPEED:
            continue
        if part == CONF_MODE:
            if CONF_AUTO_PRESET in options:
                values[part] = {"entity_id": stored, "auto": options[CONF_AUTO_PRESET],
                                "manual": options.get(CONF_MANUAL_PRESET)}
            continue
        first, second = VALUE_KEYS[part]
        if part in mappings:
            values[part] = {"entity_id": stored, first: mappings[part]["off"], second: mappings[part]["on"]}
        elif part == CONF_DIRECTION and options.get(CONF_DIRECTION_REVERSED):
            pair = two_state(part, stored)
            values[part] = {"entity_id": stored, first: pair[1][0], second: pair[0][0]}
        elif usual := default_values(part, stored):
            values[part] = {"entity_id": stored, **usual}
    for part, picks in values.items():  # a stored value its dropdown would not offer
        source = picks.get("entity_id")
        offered = value_options(ctx, part, source) if part in VALUE_KEYS and source else None
        if offered is not None and any(picks.get(name) is not None and picks[name] not in offered
                                       for name in VALUE_KEYS[part]):
            raise _refused("a stored value the page would not offer")
    draft = {**draft, "sources": picked, "values": values, "options": switches, "source_entities": kept}
    return {**draft, "gone": gone} if gone else draft
