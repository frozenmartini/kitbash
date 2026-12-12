"""The Outlet type's parts: its one role and the Add flow's page-1 pick.

Pure. The source is a ``switch`` or an ``input_boolean``: its own ``turn_on`` / ``turn_off`` are On and Off, so nothing
written is a pick of the owner's (a number or a select would need picked values). Or it is momentary
(``const.MOMENTARY_DOMAINS``): a tap On presses or runs it, nothing else is written.

Choose device lists only devices holding a switch of device class ``outlet``, and a device picked finds only those
switches, by name, all on (page 2), a disabled one left out; Choose entity lists any switch or input_boolean, a plug with no device class
included, and any button, input_button, scene or script. An entity's device class is its state's ``device_class`` attribute, else its entity-registry entry's (the
user's, else the integration's); the registry is read inside the function, so importing this module stays pure.

The Switch type shares the finders below: each takes ``fits``, the test
of a switch the type finds on a device, ``is_outlet`` unless given.
"""

from __future__ import annotations

from typing import Any

from ...const import CONF_POWER, MAX_ACCESSORIES, MAX_NAME_LENGTH, MOMENTARY_DOMAINS
from ...engine.matching import device_name
from ...tiles import fit, name_key
from ..contract import MainPart

# Choose entity and "More outlets": a switch or input_boolean, or a momentary source (``MOMENTARY_DOMAINS``: a button,
# input_button, scene or script, pressed or run by a tap On). The Switch type shares this tuple.
DOMAINS = ("switch", "input_boolean", *MOMENTARY_DOMAINS)
OUTLET_CLASS = "outlet"
# A device is listed when it has an outlet-class switch; Choose entity lists ``DOMAINS``; a picked one
# is the Outlet as it is. A device picked: its first outlet-class switch by name not yet in the device.
MAIN = MainPart(role=CONF_POWER, domains=DOMAINS, noun="switch",
                device_filter={"domain": "switch", "device_class": OUTLET_CLASS})
# No part pickers on its pages.
ADD_DOMAINS: dict[str, tuple[str, ...]] = {}


def device_class(attrs: dict[str, Any], entry: Any) -> str | None:
    """An entity's device class: its state's ``device_class`` attribute, else its registry entry's own (the user's),
    else the integration's (``original_device_class``)."""
    if attrs.get("device_class"):
        return attrs["device_class"]
    if entry is None:
        return None
    return getattr(entry, "device_class", None) or getattr(entry, "original_device_class", None)


def is_outlet(ctx: Any, entity_id: str) -> bool:
    """A ``switch`` whose device class is ``outlet``, not disabled in the entity registry (a disabled one has no state,
    so Choose device does not count it, and an Outlet over it would never answer)."""
    if entity_id.split(".", 1)[0] != "switch":
        return False
    from homeassistant.helpers import entity_registry as er

    entry = er.async_get(ctx.hass).async_get(entity_id)
    if entry is not None and getattr(entry, "disabled_by", None):
        return False
    return device_class(ctx.attrs(entity_id), entry) == OUTLET_CLASS


def by_name(ctx: Any, entity_ids: list[str]) -> list[str]:
    """The entities sorted by their names as the Home app sorts (``tiles.name_key``)."""
    return sorted(entity_ids, key=lambda entity_id: name_key(ctx.name(entity_id)))


def outlets_of(ctx: Any, entity_ids: list[str], fits: Any = is_outlet) -> list[str]:
    """The outlet-class switches among the entities (``fits``, given: those it passes), by name, each once."""
    return by_name(ctx, [entity_id for entity_id in dict.fromkeys(entity_ids) if fits(ctx, entity_id)])


def others_on_device(ctx: Any, entities: list[str], skip: Any = (), fits: Any = is_outlet) -> list[str]:
    """The outlets found on the device of each of the entities, as page 1's device pick finds them (``outlets_of``: the
    outlet-class switches of the device and its child devices, a disabled one left out), by name, without the entities
    themselves and without ``skip``. An entity on a child device (Home Assistant's ``ChildDeviceEntry``, each plug of a
    strip its own) is read from its parent, the strip, so its sibling plugs are found too; a ``via_device`` hub is not
    a parent and is never read. An entity of no device (an input_boolean, a gone one) adds none; a device shared by
    several entities is read once."""
    from ...sources import device_entity_ids

    seen: set[str] = set()
    found: list[str] = []
    for entity_id in entities:
        device = ctx.device_of(entity_id)
        if device is None:
            continue
        device_id = getattr(device, "parent_device_id", None) or device.id
        if device_id in seen:
            continue
        seen.add(device_id)
        found += device_entity_ids(ctx.hass, device_id)
    left = set(entities) | set(skip)
    return outlets_of(ctx, [entity_id for entity_id in found if entity_id not in left], fits)


def find_main(ctx: Any, entity_ids: list[str], picked: str | None, fits: Any = is_outlet) -> str | None:
    """The accessory's own entity. An entity picked: itself, when its domain fits. A device picked: its first
    outlet-class switch by name not yet in the device; with every one in the device, the first (page 1 then says it is
    used); with none, None (the engine's matching, as before)."""
    if picked is not None:
        return picked if picked.split(".", 1)[0] in DOMAINS else None
    outlets = outlets_of(ctx, entity_ids, fits)
    used = set(ctx.used())
    return next((entity_id for entity_id in outlets if entity_id not in used), outlets[0] if outlets else None)


def new_draft(ctx: Any, entity_id: str, sources: list[str], fits: Any = is_outlet) -> dict[str, Any]:
    """The Outlet's keys of a new draft: ``outlets``, the outlets found, each ``{"entity", "on"}``, all on (a device
    picked: its outlet-class switches not yet in the device, child devices too, by name; an entity picked: that one);
    ``more``, the outlets picked in "More outlets" (empty); ``names``, page 3's names by entity (empty); and for a device
    picked, ``name``, the device's name. The main is always among the outlets found."""
    keys: dict[str, Any] = {}
    if ctx.picked is None:
        used = set(ctx.used())
        found = [eid for eid in outlets_of(ctx, sources, fits) if eid not in used]
        if entity_id not in found:  # a main the engine matched without an outlet class
            found = by_name(ctx, [entity_id, *found])
        if name := device_name(ctx.device_of(entity_id)):
            keys["name"] = fit(name, MAX_NAME_LENGTH)
    else:
        found = [entity_id]
    return {"options": {}, "outlets": [{"entity": eid, "on": True} for eid in found[:MAX_ACCESSORIES]],
            "more": [], "names": {}, **keys}
