"""The registry of types: type id -> ``TYPE``, for the Add flow's pages and
for setup, the one runtime route a part is built and published by.

The only engine file that names a type: the static import list below. Each type's Add-flow modules (``pages``,
``options``, ``pictures``) are named in its ``TYPE`` by module path and imported here when a page asks, with
``importlib``, so importing the registry needs no Home Assistant (``types/<id>/__init__.py`` and what it imports are
pure). ``engine/flow.py`` loads them all at its own import (``import_all``), off Home Assistant's event loop. The order is page 1's slot order (``slot``) and the Device type list's order (today's order: fan, light,
thermostat, outlet, switch).

The runtime side: a ``device`` entry's part is built by its type's setup module (``TYPE.setup``, by default
``setup`` beside the type's ``parts``), whose ``build(hass, name, options)`` does the Home Assistant reads; a model a
registered type declares is published by the generic accessory (``publisher``). The setup modules are imported by
``import_setups``, which the package root calls at its own import; nothing here imports one at load.
"""

from __future__ import annotations

import importlib
from types import ModuleType

from ..types import type_for
from ..types.contract import DeviceType
from ..types.fan import TYPE as _FAN
from ..types.light import TYPE as _LIGHT
from ..types.outlet import TYPE as _OUTLET
from ..types.switch import TYPE as _SWITCH
from ..types.thermostat import TYPE as _THERMOSTAT

_TYPES: tuple[DeviceType, ...] = (_FAN, _LIGHT, _THERMOSTAT, _OUTLET, _SWITCH)
_BY_ID = {type_.id: type_ for type_ in _TYPES}
# Page 1 draws one slot of fields per type (``device_<n>``, ``entity_<n>``, their grey copies, ``picture_<n>``), and
# ``strings.json`` holds labels for this many slots, so a type adds no key. A ninth type is an
# engine edit: more slots here and in ``strings.json``.
MAX_TYPES = 8
if len(_TYPES) > MAX_TYPES:
    raise RuntimeError(f"{len(_TYPES)} types, page 1 has {MAX_TYPES} slots")


def types() -> tuple[DeviceType, ...]:
    """Every type, in page 1's order."""
    return _TYPES


def ids() -> tuple[str, ...]:
    """Every type id, in page 1's order."""
    return tuple(type_.id for type_ in _TYPES)


def slot(type_id: str) -> int:
    """The type's slot on page 1: its place in ``types()``, counting from 1; ``KeyError`` for an id no type has."""
    get(type_id)
    return ids().index(type_id) + 1


def get(type_id: str) -> DeviceType:
    """The type with this id; ``KeyError`` for an id no type has."""
    try:
        return _BY_ID[type_id]
    except (KeyError, TypeError):
        raise KeyError(f"no type {type_id!r}") from None


def find(type_id: object) -> DeviceType | None:
    """The type with this id, or None (a submitted Device type may be anything)."""
    try:
        return _BY_ID.get(type_id)  # type: ignore[arg-type]
    except TypeError:  # unhashable
        return None


def pages(type_id: str) -> ModuleType:
    """The type's ``pages`` module, imported when first asked."""
    return importlib.import_module(get(type_id).pages)


def options(type_id: str) -> ModuleType:
    """The type's ``options`` module, imported when first asked."""
    return importlib.import_module(get(type_id).options)


def pictures(type_id: str) -> ModuleType:
    """The type's ``pictures`` module, imported when first asked."""
    return importlib.import_module(get(type_id).pictures)


def import_all() -> None:
    """Import every type's ``pages``, ``options`` and ``pictures`` now. ``engine/flow.py`` calls it at load, which
    Home Assistant runs in its import executor: the calls above then run in the event loop on modules already in
    ``sys.modules``, which HA's loop protection allows (``homeassistant/block_async_io.py`` reports an
    ``importlib.import_module`` of a module not yet loaded as a blocking call). Not called here, so importing the
    registry stays free of Home Assistant."""
    for type_ in _TYPES:
        pages(type_.id), options(type_.id), pictures(type_.id)


# --- the runtime side ---


def setup_path(type_: DeviceType) -> str:
    """The dotted path of the type's setup module: ``TYPE.setup``, else ``setup`` beside its ``parts`` module."""
    return type_.setup or f"{type_.parts.__name__.rpartition('.')[0]}.setup"


def setup_build(type_id: str):
    """The type's runtime ``build(hass, name, options)``; ``KeyError`` for an id no type has."""
    return importlib.import_module(setup_path(get(type_id))).build


def build_part(hass, type_id: str, name: str, options: dict):
    """The model of one part of a registered type (``options`` as setup cleaned them); the caller asked ``find`` first."""
    return setup_build(type_id)(hass, name, options)


def import_setups() -> None:
    """Import every type's setup module now. The package root calls it at its own import, which Home Assistant runs in
    its import executor, so ``build_part`` never imports a module first on the event loop (as ``import_all``)."""
    for type_ in _TYPES:
        setup_build(type_.id)


def publisher(model: object) -> DeviceType | None:
    """The registered type whose HomeKit declaration publishes ``model`` (``type_for``), or None for another class.
    Matched by the declaration's ``type_id``: a type may publish by a second declaration of its own (the Switch's and
    the Outlet's ``MOMENTARY``)."""
    declaration = type_for(model)
    if declaration is None:
        return None
    return next((type_ for type_ in _TYPES if type_.homekit.type_id == declaration.type_id), None)
