"""Read-only matching and reusable assembly settings, independent of HA."""

from __future__ import annotations

from typing import Any

from .const import (
    BAREBONES_OUTLET_KEYS,
    CONF_CONTACT,
    CONF_COOLING,
    CONF_DIRECTION,
    CONF_HEATING,
    CONF_LEVELS,
    CONF_LIGHT,
    CONF_MODE,
    CONF_MODE_SELECTS,
    CONF_OSCILLATE,
    CONF_POWER,
    CONF_READING,
    CONF_SETPOINT,
    CONF_SPEED,
    CONF_TARGET,
    CONF_TEMPERATURE,
    CONF_THERMOSTAT,
    CONF_VALUE_MAPPINGS,
    EXTENDED_FIELDS,
    EXTENDED_NATIVE_DOMAINS,
    KIND_BAREBONES,
    KIND_CEILING_FAN,
    KIND_CONTACT_SENSOR,
    KIND_FAN,
    KIND_LIGHT,
    KIND_OUTLET,
    KIND_SWITCH,
    KIND_TEMPERATURE_SENSOR,
    KIND_THERMOSTAT,
)
from .controls import SCALAR_DOMAINS
# The matching kernel lives in engine/matching.py; every name stays importable from here.
from .engine.matching import (  # noqa: F401
    ROLE_ALIASES,
    ROLE_WORDS,
    EntityDescription,
    Match,
    accepted,
    match_entity,
    ranked_matches,
    role_for,
)

ENTITY_FIELDS = {
    **EXTENDED_FIELDS,
    KIND_SWITCH: (CONF_POWER,),
    KIND_OUTLET: (CONF_POWER,),
    KIND_LIGHT: (CONF_LIGHT,),
    KIND_TEMPERATURE_SENSOR: (CONF_TEMPERATURE,),
    KIND_CONTACT_SENSOR: (CONF_CONTACT,),
    KIND_FAN: (
        CONF_POWER,
        CONF_SPEED,
        CONF_DIRECTION,
        CONF_OSCILLATE,
        CONF_MODE,
        CONF_TEMPERATURE,
    ),
    KIND_CEILING_FAN: (
        CONF_POWER,
        CONF_SPEED,
        CONF_DIRECTION,
        CONF_OSCILLATE,
        CONF_MODE,
        CONF_TEMPERATURE,
        CONF_LIGHT,
    ),
    KIND_BAREBONES: (*BAREBONES_OUTLET_KEYS, CONF_TARGET, CONF_READING),
    # Auto's level number ("levels") and the other mode selects a mode spec names ("mode_selects"),
    # described so the model validates them and recovery binds them. Found by the inventory, never by name
    # matching.
    KIND_THERMOSTAT: (*EXTENDED_FIELDS[KIND_THERMOSTAT], CONF_LEVELS, CONF_MODE_SELECTS),
}
MULTIPLE_FIELDS = (CONF_MODE_SELECTS,)
# Keys the Thermostat's inventory fills; suggest_parts and the old device form leave them alone.
INVENTORY_FIELDS = (CONF_LEVELS, CONF_MODE_SELECTS)


def suggest_parts(
    kind: str, entities: list[EntityDescription]
) -> tuple[dict[str, Any], dict[str, str]]:
    suggested, reasons = {}, {}
    outlets = [m for m in ranked_matches(entities, "outlet") if m.score >= 80]
    for key in ENTITY_FIELDS[kind]:
        if key in INVENTORY_FIELDS:
            continue
        if key in BAREBONES_OUTLET_KEYS:
            index = BAREBONES_OUTLET_KEYS.index(key)
            if index < len(outlets):
                suggested[key] = outlets[index].entity_id
                reasons[key] = outlets[index].reason
            continue
        candidates = entities
        if kind in EXTENDED_FIELDS:
            allowed = (*EXTENDED_NATIVE_DOMAINS[kind][key], *SCALAR_DOMAINS)
            candidates = [entity for entity in entities if entity.domain in allowed]
        ranked = ranked_matches(candidates, role_for(key))
        if kind in EXTENDED_FIELDS:
            # Native composite entities can fill their own characteristics.
            # Preserve ties and metadata exclusions instead of choosing by order.
            native = []
            for entity, match in zip(sorted(candidates, key=lambda entity: entity.entity_id),
                                     sorted(ranked, key=lambda match: match.entity_id), strict=True):
                score = 0
                if not entity.disabled and entity.category != "diagnostic" and match.reason != "Not suggested for this control":
                    attrs = entity.attributes
                    if key == "humidity" and entity.domain == "sensor" and attrs.get("device_class") == "humidity":
                        score = 105
                native.append(Match(match.entity_id, score, "Native profile capability") if score > match.score else match)
            ranked = sorted(native, key=lambda match: (-match.score, match.entity_id))
        if match := accepted(ranked):
            suggested[key] = match.entity_id
            reasons[key] = match.reason
    if kind == KIND_THERMOSTAT and suggested.get(CONF_THERMOSTAT):
        for key in ("hvac_mode", CONF_TEMPERATURE, CONF_SETPOINT, CONF_HEATING, CONF_COOLING, "humidity", "humidity_target"):
            suggested.pop(key, None)
            reasons.pop(key, None)
    return suggested, reasons


def suggest_kind(entities: list[EntityDescription]) -> str | None:
    domains = {e.domain for e in entities if not e.disabled}
    if domains & {"climate", "water_heater"}:
        return KIND_THERMOSTAT
    for entity in entities:
        hint = entity.attributes.get("wwa_feature")
        if (
            isinstance(hint, dict)
            and not entity.disabled
            and entity.category != "diagnostic"
            and hint.get("writable") is True
            and str(hint.get("type") or "").rsplit(".", 1)[-1].casefold()
            in ("thermostat", "thermostatcontroller")
        ):
            return KIND_THERMOSTAT
    fan = "fan" in domains or any(
        match_entity(e, "speed").score >= 80 for e in entities
    )
    if fan:
        return (
            KIND_CEILING_FAN
            if any(match_entity(e, "light").score >= 80 for e in entities)
            else KIND_FAN
        )
    return None


def part_bindings(kind: str, options: dict[str, Any]) -> dict[str, str]:
    bindings = {}
    for key in ENTITY_FIELDS[kind]:
        value = options.get(key)
        if key in MULTIPLE_FIELDS:
            for entity_id in value or []:
                bindings[f"{key}:{entity_id}"] = entity_id
        elif value:
            bindings[key] = value
    return bindings


def clean_mappings(kind: str, options: dict[str, Any]) -> dict[str, dict[str, Any]]:
    bindings = part_bindings(kind, options)
    return {
        key: dict(value)
        for key, value in (options.get(CONF_VALUE_MAPPINGS) or {}).items()
        if isinstance(value, dict) and bindings.get(key) == value.get("entity_id")
    }


def mapping_for(options: dict[str, Any], key: str) -> dict[str, Any]:
    mapping = (options.get(CONF_VALUE_MAPPINGS) or {}).get(key, {})
    if not isinstance(mapping, dict):
        return {}
    entity_id = mapping.get("entity_id")
    field_name = key.split(":", 1)[0]
    bound = options.get(field_name)
    if bound == entity_id or (isinstance(bound, list) and entity_id in bound):
        return mapping
    return {}
