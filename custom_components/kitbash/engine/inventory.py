"""The thin Home Assistant reads of the engine: what a device has, in plain data.

``describe_entities`` and ``device_entity_ids`` moved here from ``sources.py``, which imports them back; the setup
reads (``select_info``, ``number_info``) stay in ``sources.py``. ``read_device`` gathers a device's whole inventory in
one call as a frozen ``DeviceReading``, so a page never reads the registries itself. Matching is not here: it is the
pure ``engine/matching.py``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from ..control import NUMBER_DOMAINS
from .matching import MODE_SELECT_DOMAINS, EntityDescription


def _friendly_name(hass: HomeAssistant, entity_id: str) -> str:
    if (state := hass.states.get(entity_id)) is not None:
        return state.name
    entry = er.async_get(hass).async_get(entity_id)
    if entry is not None and (entry.name or entry.original_name):
        return entry.name or entry.original_name or entity_id
    return entity_id


@callback
def describe_entities(hass: HomeAssistant, entity_ids: list[str]) -> list[EntityDescription]:
    registry = er.async_get(hass)
    result = []
    for entity_id in dict.fromkeys(entity_ids):
        entry = registry.async_get(entity_id)
        state = hass.states.get(entity_id)
        attrs = dict(entry.capabilities or {}) if entry else {}
        if entry:
            attrs.setdefault("supported_features", entry.supported_features or 0)
            attrs.setdefault("device_class", getattr(entry, "device_class", None) or getattr(entry, "original_device_class", None))
        if state is not None:
            attrs.update(state.attributes)
        result.append(EntityDescription(
            entity_id, _friendly_name(hass, entity_id),
            (entry.original_name or "") if entry else "", attrs,
            entry.device_id if entry else None, bool(entry.disabled_by) if entry else False,
            str(entry.entity_category) if entry and entry.entity_category else None,
        ))
    return result


@callback
def device_entity_ids(hass: HomeAssistant, device_id: str) -> list[str]:
    """Only this device and genuine child devices; never other devices on its hub. Sorted; disabled entities are
    listed too (matching scores them 0).

    Children come from the registry helper ``async_entries_for_parent_device`` (``homeassistant/helpers/
    device_registry.py``), not from a scan of ``devices.devices``: that mapping is deprecated and breaks in Home
    Assistant 2027.9.0 (the Core warning names it), and its items were never the child entries. The helper is
    present in the 2026.9.3 and 2026.10.4 sources on this box; that it exists from 2026.9.0 is not confirmed
    (no 2026.9.0 source here). The ``getattr`` guard makes the code safe where it is absent: children are then
    skipped, as they were before.
    """
    from homeassistant.helpers import device_registry as dr

    devices = dr.async_get(hass)
    entities = er.async_get(hass)
    device_ids, frontier = {device_id}, [device_id]
    children_of = getattr(dr, "async_entries_for_parent_device", None)  # absent before 2026.9
    while children_of and frontier:
        frontier = [c.id for pid in frontier for c in children_of(devices, pid) if c.id not in device_ids]
        device_ids.update(frontier)
    ids = [e.entity_id for did in device_ids
           for e in er.async_entries_for_device(entities, did, include_disabled_entities=True)]
    return sorted(ids)


@dataclass(frozen=True)
class DeviceReading:
    """What one device has, read once: plain data a page can use without touching Home Assistant again."""

    device_id: str
    entity_ids: tuple[str, ...]
    descriptions: tuple[EntityDescription, ...]
    select_options: Mapping[str, tuple[str, ...]] = field(default_factory=dict)  # every select / input_select
    number_infos: Mapping[str, object] = field(default_factory=dict)  # every number / input_number: NumberInfo
    names: Mapping[str, str] = field(default_factory=dict)  # entity id -> friendly name
    original_names: Mapping[str, str] = field(default_factory=dict)  # entity id -> registry original name or ""


@callback
def read_device(hass: HomeAssistant, device_id: str) -> DeviceReading:
    """The whole inventory of a device (and its child devices) in one call."""
    # The setup reads stay in sources.py; a module-level import would be circular.
    from ..sources import number_info, select_info

    entity_ids = tuple(device_entity_ids(hass, device_id))
    descriptions = tuple(describe_entities(hass, list(entity_ids)))
    options, infos = {}, {}
    for eid in entity_ids:
        domain = eid.split(".", 1)[0]
        if domain in MODE_SELECT_DOMAINS:
            options[eid] = tuple(select_info(hass, eid).options)
        elif domain in NUMBER_DOMAINS:
            infos[eid] = number_info(hass, eid)
    # ``describe_entities`` already read each one's friendly name and the registry's original name ("" without one).
    return DeviceReading(
        device_id, entity_ids, descriptions,
        MappingProxyType(options), MappingProxyType(infos),
        MappingProxyType({d.entity_id: d.name for d in descriptions}),
        MappingProxyType({d.entity_id: d.original_name for d in descriptions}),
    )


@callback
def read_entity_device(hass: HomeAssistant, entity_id: str | None):
    """The entity's Home Assistant device, or None."""
    from homeassistant.helpers import device_registry as dr

    entry = er.async_get(hass).async_get(entity_id) if entity_id else None
    return dr.async_get(hass).async_get(entry.device_id) if entry and entry.device_id else None
