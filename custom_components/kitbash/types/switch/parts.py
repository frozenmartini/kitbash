"""The Switch type's parts: its one role and the Add flow's page-1 pick.

Pure. The source is a ``switch`` or an ``input_boolean``: its own ``turn_on`` / ``turn_off`` are On and Off, so nothing
written is a pick of the owner's. Choose device lists devices holding a ``switch``; a device picked finds its switches
that have no entity category (a config or diagnostic switch is left out) and are not disabled, outlet-class ones
included, by name, all on (page 2). Choose entity lists any switch or input_boolean, or a momentary source (a
button, input_button, scene or script, ``const.MOMENTARY_DOMAINS``). The finders are the Outlet's
(``types/outlet/parts.py``), given ``is_switch``; the entity registry is read inside the function, so importing this
module stays pure.
"""

from __future__ import annotations

from typing import Any

from ...const import CONF_POWER
from ...model import ModelError
from ..contract import MainPart
from ..outlet.parts import DOMAINS  # noqa: F401  (the Outlet's: Choose entity, with the momentary four)
from ..outlet.parts import find_main as _find_main
from ..outlet.parts import new_draft as _new_draft

# No suggestion row of its own: what it would suggest is on the "＋ Add switch from device" page (``suggest_switches``).
MAIN = MainPart(role=CONF_POWER, domains=DOMAINS, noun="switch", device_filter={"domain": "switch"})
# What "＋ Add switch from device" finds on the same Home Assistant devices as the accessories so far (D1, D4): a
# plain switch, a button, an input button or a scene (``scene`` is here so an integration's own scene on the device is
# found; ``scenes_with_entity`` finds only Home Assistant's own); a script only by ``suggest_related``.
SINGLE_DOMAINS = ("switch", "button", "input_button", "scene")
# No part pickers on its pages.
ADD_DOMAINS: dict[str, tuple[str, ...]] = {}


def is_switch(ctx: Any, entity_id: str) -> bool:
    """A ``switch`` with no entity category and not disabled in the entity registry (a disabled one has no state and
    would never answer)."""
    if entity_id.split(".", 1)[0] != "switch":
        return False
    from homeassistant.helpers import entity_registry as er

    entry = er.async_get(ctx.hass).async_get(entity_id)
    return entry is None or not (getattr(entry, "disabled_by", None) or getattr(entry, "entity_category", None))


def find_main(ctx: Any, entity_ids: list[str], picked: str | None) -> str | None:
    """The accessory's own entity: the Outlet's rule over the switches ``is_switch`` finds. A device picked with none
    (its switches all config, diagnostic or disabled) is refused (``add_no_type``), so the engine's matching never takes
    one that is left out."""
    main = _find_main(ctx, entity_ids, picked, is_switch)
    if main is None and picked is None:
        raise ModelError("add_no_type", "No switch found in these entities")
    return main


def new_draft(ctx: Any, entity_id: str, sources: list[str]) -> dict[str, Any]:
    """The Switch's keys of a new draft: the Outlet's (``outlets``, ``more``, ``names``, and a device pick's ``name``),
    over the switches ``is_switch`` finds."""
    return _new_draft(ctx, entity_id, sources, is_switch)


def suggest_related(ctx: Any, entity_ids: list[str], device_ids: list[str]) -> list[str]:
    """The scenes and scripts that use one of ``entity_ids`` or one of ``device_ids``, by Home Assistant's own
    reference lists, each once, in this order: ``scenes_with_entity`` for each entity, ``scripts_with_entity`` for
    each entity, ``scripts_with_device`` for each device. An integration is asked only when it is set up
    (``hass.config.components``), so no first import happens on the event loop and nothing is looked up for one that
    is absent. A scene or script that names an entity only inside a template is not found."""
    components = getattr(ctx.hass.config, "components", ())
    found: list[str] = []
    if "scene" in components:
        from homeassistant.components.homeassistant.scene import scenes_with_entity

        for entity_id in entity_ids:
            found += scenes_with_entity(ctx.hass, entity_id)
    if "script" in components:
        from homeassistant.components.script import scripts_with_device, scripts_with_entity

        for entity_id in entity_ids:
            found += scripts_with_entity(ctx.hass, entity_id)
        for device_id in device_ids:
            found += scripts_with_device(ctx.hass, device_id)
    return list(dict.fromkeys(found))


def suggest_switches(ctx: Any, device_ids: list[str], lookups: list[tuple[list[str], list[str]]],
                     held: list[tuple[dict[str, Any], list[str]]]) -> list[dict[str, Any]]:
    """What the device menu's "＋ Add switch from device" row offers (D1, D4, D10, D11, D14; second read 4, 11; third
    read 14, 15; R4, R8, B2), each ``{"entity"}`` or ``{"entity", "option"}``:

    - each climate, then each fan, on the devices or named by any accessory of ``held`` (``(accessory, every entity
      it names)``; with or without a device, R8), not disabled or hidden, taken or not (a Thermostat never sends a
      preset, D5; a Fan's own fan still offers its presets, B2): a climate's presets but ``none``, when it has the
      preset feature; a fan's presets, when it has the preset feature;
    - each dropdown (a ``select`` or ``input_select`` on the devices, no entity category, not disabled or hidden, not
      taken) of two or more options: its options;
    - the single switches: an entity of ``SINGLE_DOMAINS`` on one of ``device_ids`` (the registry's order), then the
      scenes and scripts ``suggest_related`` finds for each of ``lookups`` (``(entity_ids, device_ids)`` of each
      accessory so far); each once, none with an entity category, disabled or hidden, none taken (an entity any
      accessory of ``held`` names, a preset switch's source left out); plain switches are found on the devices only;

    a preset already in the device (a preset switch of ``held`` with that option) left out. A source of any size is
    found (R5): the page draws a source whole, as one multi-pick."""
    from homeassistant.helpers import entity_registry as er

    from .presets import CLIMATE, DROPDOWNS, FAN, domain, is_preset, key, switchable

    registry = er.async_get(ctx.hass)
    taken = {entity_id for acc, names in held if not is_preset(acc) for entity_id in names}
    added = {key(acc["entity"], acc["option"]) for acc, _ in held if is_preset(acc)}
    named = [entity_id for _, names in held for entity_id in names]

    def hidden(entry: Any) -> bool:
        return entry is not None and bool(getattr(entry, "disabled_by", None) or getattr(entry, "hidden_by", None))

    on_devices = [entry for entry in registry.entities.values()
                  if entry.device_id in device_ids and not hidden(entry)]
    items: list[dict[str, Any]] = []
    for domains, free in (((CLIMATE,), True), ((FAN,), True), (DROPDOWNS, False)):
        sources = [entry.entity_id for entry in on_devices if domain(entry.entity_id) in domains and (free or not (
            entry.entity_id in taken or getattr(entry, "entity_category", None)))]
        if free:  # every climate and fan the assembly names (R8, G8)
            sources += [entity_id for entity_id in named
                        if domain(entity_id) in domains and not hidden(registry.async_get(entity_id))]
        for entity_id in dict.fromkeys(sources):
            items += [{"entity": entity_id, "option": option}
                      for option in switchable(entity_id, ctx.attrs(entity_id)) if key(entity_id, option) not in added]
    single: list[str] = [entry.entity_id for entry in on_devices
                         if domain(entry.entity_id) in SINGLE_DOMAINS and not getattr(entry, "entity_category", None)]
    for entity_ids, devices in lookups:
        for entity_id in suggest_related(ctx, entity_ids, devices):
            if not hidden(registry.async_get(entity_id)):
                single.append(entity_id)
    items += [{"entity": entity_id} for entity_id in dict.fromkeys(single) if entity_id not in taken]
    return items


def found_line(items: list[dict[str, Any]]) -> str:
    """What ``suggest_switches`` found, as one line (owner, 2026-12-09): "Found here: climate, fan and dropdown
    presets, setting switches"; only the kinds present ("Found here: dropdown presets, setting switches"; "Found here:
    setting switches"), in the order the row's page draws them (climates, fans, dropdowns, then single switches), each
    named once. Empty when nothing is found. The domains are ``presets``' own, as ``suggest_switches`` reads them."""
    from .presets import CLIMATE, DROPDOWNS, FAN, domain

    sources = {domain(item["entity"]) for item in items if "option" in item}
    words = (("climate", (CLIMATE,)), ("fan", (FAN,)), ("dropdown", DROPDOWNS))
    kinds = [word for word, domains in words if sources.intersection(domains)]
    parts = []
    if kinds:
        named = kinds[0] if len(kinds) == 1 else f"{', '.join(kinds[:-1])} and {kinds[-1]}"
        parts.append(f"{named} presets")
    if any("option" not in item for item in items):
        parts.append("setting switches")
    return f"Found here: {', '.join(parts)}" if parts else ""
