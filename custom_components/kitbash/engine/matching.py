"""Matching: which entity fills which part, the device scans and the mode picker's options.

Pure: plain data in, plain data out; nothing here imports Home Assistant or HAP-python. The Add flow reads what a
device has with these, and the model checks the saved picks with the same rules, so both use one set.

The kernel (``EntityDescription``, ``Match``, ``match_entity``, ``ranked_matches``, the role words and ``role_for``)
moved here from ``assembly.py``, which re-exports every name. ``accepted`` is the one acceptance rule (a top match of at
least 80 that is alone or leads the second by 10); ``suggest_roles``, ``ranked`` and ``tied`` build on it for a plain
role list (Fan, Light). The Thermostat's own rules (the humidity sensor's native score, the drop of the readings once a
thermostat entity is picked) are not generic: Thermostat suggestions still call ``assembly.suggest_parts``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from ..const import (
    BAREBONES_OUTLET_KEYS,
    CONF_LOCK,
    CONF_READING,
    CONF_TARGET,
)
from ..control import MODE_SELECT_DOMAINS  # also the name other modules import from here
from ..control import NUMBER_DOMAINS, POWER_PAIR_DOMAINS, SWITCH_DOMAINS
from ..controls import SCALAR_DOMAINS
from ..model import (
    FAN_DIRECTION,
    FAN_OSCILLATE,
    FAN_PRESET_MODE,
    FAN_SET_SPEED,
)

MAX_LEVELS = 12  # a number with at most this many steps of 1, and no temperature class, is a set of levels
LEVEL_FLOOR = 3  # the level finder's own floor: ``level_values`` and saved entries still accept fewer
LEVEL_DOMAINS = NUMBER_DOMAINS  # ("number", "input_number")


def device_name(device) -> str | None:
    """A Home Assistant device's name: the one its user gave it, else its own; None for no device."""
    return (device.name_by_user or device.name) if device else None


def mode_options(source_domain, source_attrs, select_options, select_names):
    """What one HomeKit mode can send, as the picker's options. A
    climate: each of its modes alone, with a preset, or with an option of another mode select; then that select's
    option alone (the climate turned on). A select: its own options, then another mode select's options. A switch
    or input_boolean: ``on`` and ``off`` only. A number is no mode source: nothing of its own.
    ``select_options``: entity id → options, in the order shown; ``select_names``: entity id → its name."""
    extras = [(f"{eid}={option}", f"{select_names.get(eid) or eid}: {option}")
              for eid, offered in select_options.items() for option in (str(o) for o in offered or ())]
    out = []
    if source_domain == "climate":
        presets = [str(p) for p in source_attrs.get("preset_modes") or ()]
        for mode in (str(m) for m in source_attrs.get("hvac_modes") or ()):
            out.append({"value": mode, "label": mode})
            if mode != "off":
                out += [{"value": f"{mode}|preset={p}", "label": f"{mode} + {p}"} for p in presets]
                out += [{"value": f"{mode}|{v}", "label": f"{mode} + {label}"} for v, label in extras]
    elif source_domain in SWITCH_DOMAINS:
        # A switch as power: its two states, and no other select (a compound pick never turns it on).
        return [{"value": "on", "label": "on"}, {"value": "off", "label": "off"}]
    elif source_domain in MODE_SELECT_DOMAINS:
        out = [{"value": str(o), "label": str(o)} for o in source_attrs.get("options") or ()]
    return out + [{"value": v, "label": label} for v, label in extras]


def find_mode_selects(source, device_entities, mode_like):
    """The other mode selects on the source's device, sorted:
    ``mode_like(entity_id)`` says whether one is named as a mode (a heater's Mode, not its Timer)."""
    return sorted(eid for eid in device_entities if eid != source
                  and eid.split(".", 1)[0] in MODE_SELECT_DOMAINS and mode_like(eid))


def level_values(minimum, maximum, step):
    """A level number's levels from 1, or None: steps of 1, at most MAX_LEVELS of them."""
    try:
        if minimum is None or maximum is None or float(step or 1) != 1:
            return None
        minimum, maximum = float(minimum), float(maximum)
    except (TypeError, ValueError):
        return None
    # The grid counts from the minimum, so a fractional one puts no level on it (0.5–3.5 has no 1, 2, 3).
    if not 0 < maximum - minimum <= MAX_LEVELS or not minimum.is_integer():
        return None
    # 1–11 is ten steps but eleven levels: LevelHandles takes at most MAX_LEVELS.
    values = list(range(int(max(minimum, 1)), int(maximum) + 1))
    return values if 0 < len(values) <= MAX_LEVELS else None


def find_levels(device_entities, attrs_of, info_of, exclude=()):
    """The first small level number on the device, sorted by entity id, as ``(entity_id, levels)`` or None: a number or input_number with no temperature device class whose range
    has at most MAX_LEVELS steps of 1. ``attrs_of(eid)`` gives its attributes; ``info_of(eid)`` its range, as an
    object with ``minimum`` / ``maximum`` / ``step`` or a ``(minimum, maximum, step)`` tuple, or None."""
    for eid in sorted(device_entities):
        if eid in exclude or eid.split(".", 1)[0] not in LEVEL_DOMAINS:
            continue
        if (attrs_of(eid) or {}).get("device_class") == "temperature":
            continue
        info = info_of(eid)
        if info is None:
            continue
        if hasattr(info, "minimum"):
            info = (info.minimum, info.maximum, getattr(info, "step", None))
        if values := level_values(*info):
            return eid, values
    return None


ROLE_ALIASES = {
    CONF_LOCK: "child_lock",  # air purifier: LockPhysicalControls, not a door lock
    CONF_READING: "temperature",
    CONF_TARGET: "setpoint",
}
ROLE_WORDS = {
    "power": ("power", "on off"),
    "speed": ("speed",),
    "direction": ("direction", "reverse"),
    "oscillate": ("oscillate", "oscillation", "swing"),
    "mode": ("mode", "preset"),
    "temperature": ("temperature", "air temp", "room temp"),
    "setpoint": (
        "set temperature",
        "target temperature",
        "setpoint",
        "target setpoint",
    ),
    "heating": ("heating", "heat setpoint", "lower setpoint"),
    "cooling": ("cooling", "cool setpoint", "upper setpoint"),
    "outlet": ("outlet", "socket", "zone", "valve"),
    "lock": ("lock",),
    "contact": ("door", "contact", "window"),
    "light": ("light", "brightness", "lamp"),
    "cover": ("cover", "blind", "shade", "curtain", "position"),
    "thermostat": ("thermostat",),
    "hvac_mode": ("thermostat mode", "hvac mode"),
    "humidity": ("humidity",),
    "humidity_target": ("target humidity", "humidity target", "humidity setpoint"),
    "mute": ("mute",), "volume": ("volume",),
    "input": ("input", "source"), "remote": ("remote",),
}


def role_for(key: str) -> str:
    if key in BAREBONES_OUTLET_KEYS:
        return "outlet"
    return ROLE_ALIASES.get(key, key)


@dataclass(frozen=True)
class EntityDescription:
    entity_id: str
    name: str
    original_name: str = ""
    attributes: dict[str, Any] = field(default_factory=dict)
    device_id: str | None = None
    disabled: bool = False
    category: str | None = None

    @property
    def domain(self) -> str:
        return self.entity_id.split(".", 1)[0]


@dataclass(frozen=True)
class Match:
    entity_id: str
    score: int
    reason: str


def clean_label(label) -> str:
    """A name as the matcher reads it: ``_ - . /`` and runs of spaces become one space, any letter case
    ("On/Off" reads "on off")."""
    return re.sub(r"\s+", " ", re.sub(r"[_\-./]+", " ", str(label or ""))).casefold().strip()


def has_word(text, words) -> bool:
    """Whether ``text``, cleaned as ``clean_label``, holds one of ``words`` as whole words, any letter case."""
    text = clean_label(text)
    return any(re.search(r"\b" + re.escape(clean_label(word)) + r"\b", text) for word in words)


def match_entity(entity: EntityDescription, role: str) -> Match:
    attrs = entity.attributes
    hint = attrs.get("wwa_feature") or {}
    if not isinstance(hint, dict):
        hint = {}
    feature_type = str(hint.get("type") or "").rsplit(".", 1)[-1].casefold()
    writable = role not in ("temperature", "contact", "humidity")
    if (
        entity.disabled
        or entity.category == "diagnostic"
        or (writable and hint.get("writable") is False)
    ):
        return Match(entity.entity_id, 0, "Not suggested for this control")
    domain = entity.domain
    labels = tuple(clean_label(label) for label in (hint.get("label") or "", entity.original_name, entity.name))
    names = " ".join(labels)
    if role == "oscillate" and (
        hint.get("role") == "oscillation_angle"
        or "angle" in names
        or (
            feature_type in ("range", "rangecontroller")
            and hint.get("role") != "oscillate"
        )
    ):
        return Match(entity.entity_id, 0, "Oscillation angle has no implied off value")
    if role == "oscillate" and (
        hint.get("role") == "direction"
        or any(word in names for word in ROLE_WORDS["direction"])
    ):
        # A window fan's Exhaust / Direct is airflow direction, not swing (2026-10-12 notes).
        return Match(entity.entity_id, 0, "Direction is not oscillation")
    if role == "speed" and (
        hint.get("ordered") is False
        or (
            feature_type in ("mode", "modecontroller")
            and hint.get("ordered") is not True
        )
    ):
        return Match(entity.entity_id, 0, "Mode options have no confirmed speed order")
    if (
        role == "temperature"
        and feature_type in ("thermostat", "thermostatcontroller")
        and hint.get("role") != "temperature"
    ):
        return Match(
            entity.entity_id,
            0,
            "Thermostat feature does not identify a temperature reading",
        )
    allowed = {
        "power": ("fan", "switch", "input_boolean", *SCALAR_DOMAINS),
        "speed": ("fan", *SCALAR_DOMAINS),
        "direction": ("fan", "switch", "input_boolean", *SCALAR_DOMAINS),
        "oscillate": ("fan", "switch", "input_boolean", *SCALAR_DOMAINS),
        "mode": ("fan", "switch", "input_boolean", *SCALAR_DOMAINS),
        "temperature": ("sensor", *SCALAR_DOMAINS),
        "contact": ("binary_sensor", "sensor", "input_boolean", *SCALAR_DOMAINS),
        "lock": ("lock", "switch", "input_boolean", *SCALAR_DOMAINS),
        "light": ("light", *SCALAR_DOMAINS),
        "cover": ("cover", *SCALAR_DOMAINS),
        "thermostat": ("climate", "water_heater", *SCALAR_DOMAINS),
        "outlet": ("switch", "input_boolean", *SCALAR_DOMAINS),
        "child_lock": ("switch", "input_boolean", *SCALAR_DOMAINS),
        "hvac_mode": ("climate", *SCALAR_DOMAINS),
        "humidity": ("sensor", "climate", "humidifier", *SCALAR_DOMAINS),
        "humidity_target": ("humidifier", *SCALAR_DOMAINS),
        "mute": ("media_player", "switch", "input_boolean", *SCALAR_DOMAINS),
        "volume": ("media_player", *SCALAR_DOMAINS),
        "input": ("media_player", *SCALAR_DOMAINS),
        "remote": ("remote", *SCALAR_DOMAINS),
    }.get(role, SCALAR_DOMAINS)
    if domain not in allowed:
        return Match(entity.entity_id, 0, "Choose manually if appropriate")
    feature_role = hint.get("role")
    if feature_type in ("thermostat", "thermostatcontroller") and feature_role in (
        None,
        "setpoint",
    ):
        # Alexa keeps the parent feature key/role for each split setpoint.
        # The property identifies the actual heating or cooling threshold.
        feature_role = {
            "targetSetpoint": "setpoint",
            "lowerSetpoint": "heating",
            "upperSetpoint": "cooling",
            "thermostatMode": "hvac_mode",
        }.get(hint.get("property"), feature_role)
    if feature_type in ("thermostat", "thermostatcontroller") and hint.get("property") == "thermostatMode":
        feature_role = "hvac_mode"
    if not feature_role:
        feature_role = {
            "power": "power",
            "powercontroller": "power",
            "lockcontroller": "lock",
            "temperaturesensor": "temperature",
            "contactsensor": "contact",
            "contact": "contact",
        }.get(feature_type)
    if feature_role == role:
        return Match(entity.entity_id, 120, "Integration feature metadata")
    if feature_role and feature_role != role:
        return Match(entity.entity_id, 10, "Integration describes another feature")
    native = {"power": "fan", "lock": "lock", "cover": "cover", "light": "light"}
    if domain == native.get(role):
        return Match(entity.entity_id, 110, f"Native {domain} control")
    if role == "thermostat" and domain in ("climate", "water_heater"):
        return Match(entity.entity_id, 110, "Native thermostat capabilities")
    features = int(attrs.get("supported_features") or 0)
    bit = {
        "speed": FAN_SET_SPEED,
        "direction": FAN_DIRECTION,
        "oscillate": FAN_OSCILLATE,
        "mode": FAN_PRESET_MODE,
    }.get(role, 0)
    if domain == "fan" and bit and features & bit:
        return Match(entity.entity_id, 110, "Fan supports this feature")
    if (
        role == "temperature"
        and attrs.get("device_class") == "temperature"
        and domain == "sensor"
    ):
        return Match(entity.entity_id, 105, "Temperature device class")
    if role == "contact" and attrs.get("device_class") in (
        "door",
        "window",
        "opening",
        "garage_door",
    ):
        return Match(entity.entity_id, 105, "Door/window contact device class")
    if role == "temperature" and any(
        word in names for word in ("setpoint", "set temperature", "target", "threshold")
    ):
        return Match(entity.entity_id, 0, "Target rather than a temperature reading")
    if role == "mode":
        # Some integrations expose Auto/Manual as a toggle named just Auto.
        # Match the feature label, not arbitrary uses of 'auto' (auto lock,
        # auto shutoff, etc.). Explicit integration roles already won above.
        if domain in ("switch", "input_boolean", *SCALAR_DOMAINS) and any(re.fullmatch(r"(?:fan )?(?:auto|automatic)(?: mode)?", label)
               or re.search(r"\bfan (?:auto|automatic)(?: mode)?$", label)
               or re.fullmatch(r"(?:auto|automatic)(?:\s*/\s*| )manual", label) for label in labels):
            return Match(entity.entity_id, 85, "Auto/Manual control name")
        if domain == "select":
            options = {str(option).strip().casefold() for option in attrs.get("options") or ()}
            if len(options) == 2 and options & {"auto", "automatic"} and options & {"manual", "normal"}:
                return Match(entity.entity_id, 85, "Select offers Auto and Manual")
    if role == "child_lock":
        words = ("child lock", "control lock", "keypad lock")
    elif role == "power" and _names_another_part(names):
        words = ("power",)  # "Oscillation On/Off" is the oscillation's switch, not the power
    else:
        words = ROLE_WORDS.get(role, ())
    if any(re.search(r"\b" + re.escape(word) + r"\b", names) for word in words):
        return Match(entity.entity_id, 85, "Feature name matches this part")
    return Match(entity.entity_id, 10, "Available for manual selection")


def _names_another_part(names: str) -> bool:
    """Whether a cleaned name holds another part's word: its "On/Off" then switches that part, so "on off"
    no longer counts as power; "power" itself still does."""
    return any(has_word(names, words) for role, words in ROLE_WORDS.items() if role != "power")


def ranked_matches(entities: list[EntityDescription], role: str) -> list[Match]:
    return sorted(
        (match_entity(e, role) for e in entities), key=lambda m: (-m.score, m.entity_id)
    )


def accepted(ranked: list[Match]) -> Match | None:
    """The one acceptance rule: the top match if it scores at least 80 and is the sole candidate or leads the second
    by at least 10, else None (a miss, or a tie). ``ranked`` is ``ranked_matches`` / ``ranked`` output."""
    if (
        ranked
        and ranked[0].score >= 80
        and (len(ranked) == 1 or ranked[0].score - ranked[1].score >= 10)
    ):
        return ranked[0]
    return None


def tied(ranked: list[Match]) -> bool:
    """True when the top match alone would be accepted (it scores at least 80) but ``accepted`` is None: a second
    match is within 10 of it. A part is *not found* when no match scores 80 (``ranked_matches`` still lists every
    candidate, an unmatched one at 10). The 80 is not repeated here: the top match alone is run through ``accepted``."""
    return accepted(ranked[:1]) is not None and accepted(ranked) is None


def ranked(entities: list[EntityDescription], role: str, domains=None) -> list[Match]:
    """The ranked matches for one role, best first. ``domains`` (optional) keeps only entities in those domains
    before ranking. ``role`` goes through ``role_for``, as ``suggest_parts`` does."""
    candidates = entities
    if domains is not None:
        candidates = [entity for entity in entities if entity.domain in domains]
    return ranked_matches(candidates, role_for(role))


def suggest_roles(
    entities: list[EntityDescription], roles, domains: dict[str, Any] | None = None, fits=None
) -> dict[str, tuple[str, str]]:
    """``{role: (entity_id, reason)}`` for every role in ``roles`` that ``accepted`` accepts; a tie or a miss yields
    nothing for that role. ``domains`` is an optional ``{role: allowed domains}``; ``fits`` an optional
    ``fits(role, entity) -> bool``. Both keep an entity out before ranking. The generic loop of
    ``assembly.suggest_parts`` for a plain role list (a Fan's, a Light's)."""
    found = {}
    for role in roles:
        candidates = [entity for entity in entities if fits is None or fits(role, entity)]
        if match := accepted(ranked(candidates, role, (domains or {}).get(role))):
            found[role] = (match.entity_id, match.reason)
    return found


# ---- Generic finders over one device's entities: a role or a word
# list is a constant named for what it is, and no type is named here.

POWER_DOMAINS = SWITCH_DOMAINS  # ("switch", "input_boolean"): what can be a device's power
EXTRA_COMMAND_DOMAINS = POWER_PAIR_DOMAINS  # one tuple: the grammar parses exactly what the finder offers
EXTRA_COMMAND_WORDS = ("mode", "preset", "auto")  # a name holding one of these, as a whole word
LEVEL_NAME_WORDS = ("speed", "level")  # a select is a level source only when its name holds one
SPEED_WORDS = ("speed",)  # "<n> speed" in the Level knob's line; else "<n> levels"
# A list holding any of these, as a whole word in any option, is a list of modes, never of levels (the owner:
# "the preset mode sometime has 'fan mode': manual, auto, sleep, natural. This is not level").
MODE_WORDS = ("manual", "auto", "automatic", "sleep", "natural", "nature", "eco", "smart", "breeze", "comfort")
# The plain words of a mode part's two states, Auto's and Manual's, each in order of
# preference: a select's option or a preset that is exactly one of these is that state. A type's own value table names
# them; the Thermostat's ``prefill`` imports them back under its own names.
AUTO_WORDS = ("auto", "automatic")
MANUAL_WORDS = ("manual", "normal")
FAN_MODE_ATTRIBUTE, FAN_MODE_SERVICE = "fan_mode", "climate.set_fan_mode"


def plain_option(options, words) -> str | None:
    """The one option whose whole text, cleaned as ``clean_label``, equals one of ``words``, as written; None when no
    option does or more than one does. Equality, never containment: "Not auto" and "Auto off"
    are not "auto"."""
    wanted = {clean_label(word) for word in words}
    found = [str(option) for option in options or () if clean_label(option) in wanted]
    return found[0] if len(found) == 1 else None


def entity_label(entity: EntityDescription) -> str:
    """An entity's own name, as a page line shows it ("Mode", not "Heater Mode"): the registry's original
    name, else the friendly name, else the entity id (as the mode picker's ``select_names`` are built)."""
    return entity.original_name or entity.name or entity.entity_id


def own_name(full: str, device: str | None) -> str:
    """An entity's name less its device's, as Home Assistant composes a friendly name ("<device> <entity>"): "Fan"
    from "Living Room Heater Fan" on the device "Living Room Heater". The whole name when it does not start with the
    device's name and a space, or when nothing is left (an entity named as its device)."""
    if device and full[:len(device)].casefold() == device.casefold() and full[len(device):len(device) + 1] == " ":
        rest = full[len(device):].strip()
        if rest:
            return rest
    return full


def _live(entities):
    return [entity for entity in entities if not entity.disabled]


def find_power_switch(entities: list[EntityDescription], picked: str | None = None) -> str | None:
    """A device's power switch: the switch or input_boolean picked; else the only one on the device
    (disabled ones not counted); else the one ``accepted`` for the ``power`` role ("Power", "On/Off"); else None
    (none named, or a tie)."""
    if picked and picked.split(".", 1)[0] in POWER_DOMAINS:
        return picked
    switches = [entity for entity in _live(entities) if entity.domain in POWER_DOMAINS]
    if len(switches) == 1:
        return switches[0].entity_id
    match = accepted(ranked(switches, "power", POWER_DOMAINS))
    return match.entity_id if match else None


def _states(entity: EntityDescription) -> list[str]:
    if entity.domain in SWITCH_DOMAINS:
        return ["on", "off"]
    return [str(option) for option in entity.attributes.get("options") or ()]


def extra_command_lines(entities: list[EntityDescription], power: str | None = None,
                        include=()) -> list[tuple[str, str, str]]:
    """The Extra command's candidates: the device's selects, input_selects, switches and
    input_booleans named mode, preset or auto (whole words), the power switch excluded, sorted by entity id; one
    line per state, as ``(entity_id, state, label)`` with the label "<entity name>: <state>" (a select's options in
    its own order; a switch's ``on``, ``off``). ``include``: entity ids listed whatever their name (a select with
    no Off picked on page 1 beside a power switch)."""
    out = []
    for entity in sorted(_live(entities), key=lambda e: e.entity_id):
        if entity.entity_id == power or entity.domain not in EXTRA_COMMAND_DOMAINS:
            continue
        if entity.entity_id not in include and not any(
                has_word(label, EXTRA_COMMAND_WORDS) for label in (entity.original_name, entity.name)):
            continue
        label = entity_label(entity)
        out += [(entity.entity_id, state, f"{label}: {state}") for state in _states(entity)]
    return out


def climate_mode_lines(climate: EntityDescription) -> list[tuple[str, str, str]]:
    """A climate's first dropdown: its own modes as it names them, plain words; no preset, no combination."""
    return [(climate.entity_id, str(mode), str(mode)) for mode in climate.attributes.get("hvac_modes") or ()]


def select_mode_lines(select: EntityDescription) -> list[tuple[str, str, str]]:
    """A mode select's first dropdown: each option as "<entity name>: <option>"."""
    label = entity_label(select)
    return [(select.entity_id, option, f"{label}: {option}") for option in _states(select)]


def switch_mode_lines(entities: list[EntityDescription]) -> list[tuple[str, str, str]]:
    """A power-switch device's first dropdown: every switch and input_boolean of the device, sorted by
    entity id, as "<entity name>: on" and "<entity name>: off"."""
    return [(entity.entity_id, state, f"{entity_label(entity)}: {state}")
            for entity in sorted(_live(entities), key=lambda e: e.entity_id) if entity.domain in POWER_DOMAINS
            for state in ("on", "off")]


@dataclass(frozen=True)
class LevelSource:
    """One level source of a device. ``kind``: ``"number"`` (``values`` the whole numbers from 1),
    ``"select"`` (its options in the device's order) or ``"attribute"`` (a climate's ``fan_modes``, written with
    ``service`` on ``attribute``). ``labels``: each value as text. ``speed``: whether its name says speed."""

    entity_id: str
    kind: str
    values: tuple
    labels: tuple
    speed: bool
    attribute: str | None = None
    service: str | None = None


def _is_mode_list(values) -> bool:
    return any(has_word(value, MODE_WORDS) for value in values)


def _level_count_ok(values) -> bool:
    return LEVEL_FLOOR <= len(values) <= MAX_LEVELS


def find_level_sources(entities: list[EntityDescription]) -> list[LevelSource]:
    """Every level source of a device: a number or input_number as ``find_levels`` takes it (no
    temperature class, whole steps from a whole minimum); a select or input_select only when named speed or level;
    a climate's ``fan_modes``. Each with 3 to 12 values (the floor of 3 is this finder's only), and never a list
    holding a mode word (``MODE_WORDS``). Named speed or level first, then by entity id."""
    found = []
    for entity in _live(entities):
        attrs, names = entity.attributes, (entity.original_name, entity.name)
        named = any(has_word(label, LEVEL_NAME_WORDS) for label in names)
        speed = any(has_word(label, SPEED_WORDS) for label in names)
        source = None
        if entity.domain in LEVEL_DOMAINS:
            if attrs.get("device_class") == "temperature":
                continue
            values = level_values(attrs.get("min"), attrs.get("max"), attrs.get("step"))
            if values and _level_count_ok(values):
                source = LevelSource(entity.entity_id, "number", tuple(values), tuple(str(v) for v in values), speed)
        elif entity.domain in MODE_SELECT_DOMAINS and named:
            values = tuple(_states(entity))
            if _level_count_ok(values) and not _is_mode_list(values):
                source = LevelSource(entity.entity_id, "select", values, values, speed)
        elif entity.domain == "climate":
            values = tuple(str(mode) for mode in attrs.get("fan_modes") or ())
            if _level_count_ok(values) and not _is_mode_list(values):
                source = LevelSource(entity.entity_id, "attribute", values, values, speed,
                                     FAN_MODE_ATTRIBUTE, FAN_MODE_SERVICE)
        if source:
            found.append((not named, entity.entity_id, source))
    return [source for *_, source in sorted(found, key=lambda item: item[:2])]


def find_named(entities, words, leave_out=(), domains=(), skip=()) -> str | None:
    """The id of the one entity of ``domains`` whose own name (the registry's ``original_name``, the name the
    integration gave it; never the friendly name, which carries the device's name, nor a name the user gave it) holds
    one of ``words`` as whole words, any letter case, and none of ``leave_out``; None when no entity does, or more
    than one. An entity with no own name is never a candidate, nor is a disabled or diagnostic
    one (as in ``match_entity``), nor an id in ``skip``. A type supplies its parts' words."""
    taken = set(skip or ())
    found = [
        entity.entity_id
        for entity in entities
        if entity.domain in domains
        and entity.entity_id not in taken
        and not entity.disabled
        and entity.category != "diagnostic"
        and has_word(entity.original_name or "", words)
        and not has_word(entity.original_name or "", leave_out)
    ]
    return found[0] if len(found) == 1 else None
