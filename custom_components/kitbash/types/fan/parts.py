"""The Fan type's parts: roles, their source domains, the picked values, and the model build from saved options.

Pure. The setup-time reads (``sources.fan_info`` and friends) are the caller's: ``build`` takes each as a callable
with Home Assistant already bound (``partial(fan_info, hass)``), so the options-to-model map below is today's map
moved unchanged, peers included. ``homekit/generic.py`` refuses a model with a light, a temperature
or named speeds; the Add flow never makes one. The Add flow's page declarations (``MAIN``, ``PARTS``,
``ADD_DOMAINS``, the value pairs, ``can_fill``, ``new_draft``) follow the build; ``can_fill`` and ``new_draft`` import
their Home Assistant reads inside the function, so importing this module stays pure.
"""

from __future__ import annotations

from typing import Any, Callable

from ...assembly import mapping_for
from ...const import (
    CONF_AUTO_PRESET,
    CONF_DIRECTION,
    CONF_DIRECTION_REVERSED,
    CONF_FAN,
    CONF_MANUAL_PRESET,
    CONF_MODE,
    CONF_NAMED_SPEEDS,
    CONF_OMIT,
    CONF_OSCILLATE,
    CONF_POWER,
    CONF_SPEED,
    CONF_TEMPERATURE,
)
from ...engine.matching import AUTO_WORDS, MANUAL_WORDS
from ...model import AssembledFan, build_assembled_fan
from ...model import FAN_DIRECTION, FAN_OSCILLATE, FAN_PRESET_MODE, FAN_SET_SPEED
from ..contract import MainPart

ROLES = (CONF_POWER, CONF_SPEED, CONF_DIRECTION, CONF_OSCILLATE, CONF_MODE)
# The source domains each role takes (``assembly.py``'s matching table).
_SCALAR = ("number", "input_number", "select")
DOMAINS = {
    CONF_POWER: ("fan", "switch", "input_boolean", *_SCALAR),
    CONF_SPEED: ("fan", *_SCALAR),
    CONF_DIRECTION: ("fan", "switch", "input_boolean", *_SCALAR),
    CONF_OSCILLATE: ("fan", "switch", "input_boolean", *_SCALAR),
    CONF_MODE: ("fan", "switch", "input_boolean", *_SCALAR),
}
# The two values the owner picks for a part, never guessed (owner, 2026-11-03): the value-mapping keys.
PICKED = {CONF_OSCILLATE: ("off", "on"), CONF_DIRECTION: ("off", "on"), CONF_MODE: ("auto", "manual")}


def build(
    name: str,
    options: dict,
    *,
    fan_info: Callable[[Any], Any],
    light_info: Callable[[Any], Any],
    number_info: Callable[..., Any],
    select_info: Callable[..., Any],
    mode_options: Callable[[Any], Any],
) -> AssembledFan:
    """The fan model from a ``fan`` part's options; each read is ``sources.<read>`` with ``hass`` bound."""
    # Entries made before the parts existed stored the fan under "fan".
    power = options.get(CONF_POWER) or options.get(CONF_FAN)
    speed = options.get(CONF_SPEED) or None
    direction = options.get(CONF_DIRECTION) or None
    mode = options.get(CONF_MODE) or None
    # The fan-only kind never carries a light, whatever the options say.
    light = None
    return build_assembled_fan(
        name,
        power,
        speed_entity_id=speed,
        direction_entity_id=direction,
        direction_reversed=bool(options.get(CONF_DIRECTION_REVERSED)),
        oscillate_entity_id=options.get(CONF_OSCILLATE) or None,
        light_entity_id=light,
        temperature_entity_id=options.get(CONF_TEMPERATURE) or None,
        named_speeds=bool(options.get(CONF_NAMED_SPEEDS)),
        mode_entity_id=mode,
        auto_option=options.get(CONF_AUTO_PRESET),
        manual_option=options.get(CONF_MANUAL_PRESET),
        fan_info=fan_info(power),
        light_info=light_info(light),
        number_info=number_info(speed, mapping_for(options, CONF_SPEED)),
        select_info=select_info(speed, mapping_for(options, CONF_SPEED)),
        direction_select_info=select_info(direction, mapping_for(options, CONF_DIRECTION)),
        oscillate_number_info=number_info(options.get(CONF_OSCILLATE)),
        oscillate_select_info=select_info(options.get(CONF_OSCILLATE)),
        mode_options=mode_options(mode),
        omit=options.get(CONF_OMIT) or (),
    )


# --- the Add flow's pages (moved here from the old Add-flow module) ---

# Page 1: the fan's power is the accessory's own entity; a fan, switch or helper picked is it as it is. A device is
# listed when it has a fan; other fans among its entities are accessories of their own.
MAIN = MainPart(role=CONF_POWER, domains=("fan", "switch", "input_boolean"), noun="fan",
                device_filter={"domain": "fan"}, own_domain="fan", suggest_domains=("fan",))
# Page 2's switches, in the order they are offered.
SWITCHES = ("oscillate", "direction", "fan_mode")
# A fan's parts, matched from its device by the builder's acceptance rule (``engine.matching.accepted``). The switch
# that turns a part on; speed has none, it is always there.
PARTS = {CONF_SPEED: None, CONF_OSCILLATE: "oscillate", CONF_DIRECTION: "direction", CONF_MODE: "fan_mode"}
# What each part's picker offers on the Add flow's pages: narrower than ``DOMAINS`` (no number for direction or
# Manual / Auto). Kept as the pages offer it today, not unified with ``DOMAINS``.
ADD_DOMAINS = {
    CONF_SPEED: ("fan", "select", "number", "input_number"),
    CONF_OSCILLATE: ("fan", "switch", "input_boolean", "select", "number", "input_number"),
    CONF_DIRECTION: ("fan", "switch", "input_boolean", "select"),
    CONF_MODE: ("fan", "switch", "input_boolean", "select"),
}
# The fan's own feature that can fill a part, and its name as HA's entity selector filters by it: a part's picker
# lists a fan only with that feature (owner, 2026-11-04).
PART_FEATURES = {CONF_SPEED: FAN_SET_SPEED, CONF_OSCILLATE: FAN_OSCILLATE,
                 CONF_DIRECTION: FAN_DIRECTION, CONF_MODE: FAN_PRESET_MODE}
FEATURE_NAMES = {CONF_SPEED: "SET_SPEED", CONF_OSCILLATE: "OSCILLATE", CONF_DIRECTION: "DIRECTION",
                 CONF_MODE: "PRESET_MODE"}
# The two values the owner picks for a part's select (or number, or a fan's presets), never guessed (owner,
# 2026-11-03): Off and On, Auto and Manual. Direction is Off and On too: On is the Home app's lit Direction button,
# Off the unlit one, never clockwise words (owner, 2026-11-10). The same keys as ``PICKED``.
VALUE_KEYS = PICKED
# A two-state source of oscillate or direction: its two values, labelled, in the order of the part's pair (Off then
# On). Page 3 fills them in this way round; the owner may swap them (owner, 2026-11-04). A swapped direction is
# stored as ``direction_reversed``, a swapped oscillate as its value mapping.
TOGGLE_PAIR = (("off", "Off"), ("on", "On"))
# Manual / Auto from a switch or helper: Auto is On to start, and may be swapped too (owner, 2026-11-04).
MODE_PAIR = (("on", "On"), ("off", "Off"))
TWO_STATE = {
    CONF_OSCILLATE: {"switch": TOGGLE_PAIR, "input_boolean": TOGGLE_PAIR, "fan": TOGGLE_PAIR},
    CONF_DIRECTION: {"switch": TOGGLE_PAIR, "input_boolean": TOGGLE_PAIR,
                     "fan": (("reverse", "Reverse"), ("forward", "Forward"))},  # forward is On (lit)
    CONF_MODE: {"switch": MODE_PAIR, "input_boolean": MODE_PAIR},
}
# The plain words of each value, keyed as ``VALUE_KEYS``: a select's option, or a fan's preset,
# that is exactly one of them opens filled (``engine.matching.plain_option``). The owner's six words, plus automatic
# and normal; Direction's forward is On (lit), never clockwise words.
PLAIN_WORDS = {
    CONF_OSCILLATE: {"off": ("off",), "on": ("on",)},
    CONF_DIRECTION: {"off": ("reverse",), "on": ("forward",)},
    CONF_MODE: {"auto": AUTO_WORDS, "manual": MANUAL_WORDS},
}


def part_filter(part: str) -> list[dict[str, Any]]:
    """What a part's picker lists, as plain data (each dict one ``EntityFilterSelectorConfig``): its domains, and a
    fan only with the part's feature. The frontend filters by ``filter`` alone once it is there; Core checks the
    domain on submit."""
    others = [domain for domain in ADD_DOMAINS[part] if domain != "fan"]
    return [{"domain": others},
            {"domain": "fan", "supported_features": [f"fan.FanEntityFeature.{FEATURE_NAMES[part]}"]}]


def can_fill(ctx: Any, part: str, entity_id: str) -> bool:
    """Whether the entity can fill the part: a fan with the part's feature; any other of its domains, except an
    airflow direction offered as Oscillate."""
    from ...assembly import match_entity
    from ...sources import describe_entities, fan_info

    domain = entity_id.split(".", 1)[0]
    if part == CONF_OSCILLATE and domain != "fan" and match_entity(
            describe_entities(ctx.hass, [entity_id])[0], "oscillate").reason == "Direction is not oscillation":
        return False  # an airflow direction is never offered as Oscillate / Swing
    if domain == "fan" and part in PART_FEATURES:
        return bool(fan_info(ctx.hass, entity_id).supported_features & PART_FEATURES[part])
    return True


def new_draft(ctx: Any, entity_id: str, sources: list[str]) -> dict[str, Any]:
    """The fan's keys of a new draft (owner, 2026-11-11): the whole device read once, each part ranked, and
    every switch drawn.

    - found with confidence: ``matching.accepted`` holds, or the fan has the part's own feature. Its switch starts
      on with its picker filled, Manual / Auto included.
    - tied (the top match scores 80 or more but another is within 10) or not found: its switch starts off and its
      picker empty. The picker still lists every entity of the part's kinds, so an outside entity can be bound.

    Only what the part's picker takes is ranked (``ADD_DOMAINS`` and ``can_fill``), so a switch never starts on with
    an entity the picker refuses: a number as Direction, a fan without the part's feature."""
    from ...engine.matching import suggest_roles
    from ...sources import describe_entities, fan_info

    entities = describe_entities(ctx.hass, sources)
    found = {part: entity_id for part, (entity_id, _reason) in suggest_roles(
        entities, PARTS, ADD_DOMAINS, lambda part, entity: can_fill(ctx, part, entity.entity_id)).items()}
    # A part nothing else matched is the fan's own, where the fan has the feature.
    features = fan_info(ctx.hass, entity_id).supported_features
    for part, feature in PART_FEATURES.items():
        if not found.get(part) and features & feature:
            found[part] = entity_id
    # Each part that opens on has its two values filled where the option names are plain.
    from .options import opening_values

    values = {part: pair for part, source in found.items() if (pair := opening_values(ctx, part, source))}
    return {"sources": found, "options": {switch: part in found for part, switch in PARTS.items() if switch},
            "values": values}
