"""Names the Home app gives a service, kept across restarts.

Renaming a tile or a sub-tile in the Home app writes the service's
``ConfiguredName`` to the accessory, and the Home app then takes whatever value
the accessory publishes as the name. HAP-python keeps a written value in memory
only. Each Core start or entry reload rebuilds the accessory with
``ConfiguredName`` set to the Home Assistant name, and the Home app puts that
name back. Measured on Bed: its two outlets were renamed ``Down`` and ``Up`` on
2026-10-18 and had to be renamed again on 2026-10-22.

So kitbash stores every ``ConfiguredName`` write, per config entry, and writes
it back before the accessory is published. Entries are keyed the way instance
ids are, by service type and ``unique_id``, never by position.

Each saved name records the Home Assistant name it replaced. When that name
changes on the Home Assistant side, the new Home Assistant name wins and the
saved name is dropped. When the last controller unpairs, every saved name is
dropped, so removing the accessory from the Home app and adding it again starts
from the Home Assistant names.

At pairing the Home app writes its own default to every ``ConfiguredName``
("Outlet", "Outlet 2", ...), and it sorts the opened view by name. Kitbash's
name is put back **once per service** (owner, 2026-11-16): the first write that is only Home's
default for that service (``is_home_default``: the word alone, or the word, a
space and a number) is not stored, the characteristic is set back to the name
kitbash publishes (the saved name if there is one, else the Home Assistant
name) with a notify, and the service goes on the store's ``undone`` list. Every
later write to a service on the list is kept, default-looking or not, and a
kept name is published again after a restart. The list is emptied with the
names when the last controller unpairs, so a re-add is a first setup
again. A store written before the list existed, loaded on a paired driver, puts
every service bound then on the list: their first setup is past. Only the
``Outlet`` and ``Switch`` services have a word here ("Switch", "Switch 2" measured
2026-11-15).

A kept rename of an accessory of a kind in ``ENTRY_NAME_KINDS`` becomes the
accessory's name in the config entry, through the ``rename`` hook
``__init__.py`` gives ``bind``; ``renamed_options`` decides whether the entry
takes it. Then the store keeps no copy for that service. Every other kept
name stays in the store alone, as before.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store
from pyhap.accessory import Accessory
from pyhap.characteristic import Characteristic

from .const import DOMAIN
from .engine.validate import clean_name
from .model import ModelError

NAME_STORE_VERSION = 1
NAME_STORE_KEY = DOMAIN + ".names.{entry_id}"
CONFIGURED_NAME = "ConfiguredName"
# HAP service -> the word the Home app names it with by default.
HOME_DEFAULT_WORDS = {"Outlet": "Outlet", "Switch": "Switch"}
# The accessory kinds whose kept Home rename becomes the accessory's name in the entry.
ENTRY_NAME_KINDS = ("outlet", "switch")


def is_home_default(service_type_word: str | None, value: Any) -> bool:
    """Whether ``value`` is the Home app's own default name: the word, or the
    word, a space and a number ("Outlet", "Outlet 2")."""
    if not service_type_word or not isinstance(value, str):
        return False
    if value == service_type_word:
        return True
    prefix = service_type_word + " "
    number = value[len(prefix):]
    return (
        value.startswith(prefix)
        and number.isascii()
        and number.isdecimal()
    )


def undoes(service_type_word: str | None, value: Any, undone_before: bool) -> bool:
    """Whether a ``ConfiguredName`` write is put back: it is Home's default for the service, and no default was
    undone on that service before."""
    return not undone_before and is_home_default(service_type_word, value)


def first_undone(keys: Any, paired: bool) -> set[str]:
    """What goes on the ``undone`` list at the first load of a store that holds none: every service bound now
    when the driver is paired (their first setup is past), else none."""
    return set(keys) if paired else set()


def renamed_options(options: Any, accessory_id: Any, name: Any) -> dict[str, Any] | None:
    """The entry's options with accessory ``accessory_id`` named ``name``, or None when the entry does not take it:
    no such accessory, a kind not in ``ENTRY_NAME_KINDS``, a name ``clean_name`` refuses (empty after trimming,
    longer than ``MAX_NAME_LENGTH``), or another accessory's name in the device, case ignored. The name is stored as
    written, as the characteristic holds it. Pure: nothing is changed in ``options``."""
    accessories = options.get("accessories") if hasattr(options, "get") else None
    if not isinstance(accessories, list):
        return None
    index = next((i for i, part in enumerate(accessories)
                  if isinstance(part, dict) and part.get("id") == accessory_id), None)
    if index is None or accessories[index].get("kind") not in ENTRY_NAME_KINDS:
        return None
    try:
        cleaned = clean_name(name)
    except ModelError:
        return None
    for i, part in enumerate(accessories):
        if i == index or not isinstance(part, dict) or not isinstance(part.get("name"), str):
            continue
        if part["name"].strip().casefold() == cleaned.casefold():
            return None
    new = deepcopy(dict(options))
    new["accessories"][index]["name"] = name
    return new


def service_key(service: Any) -> str:
    """The key a service's name is kept under: its type and ``unique_id``, as ``iids.py`` keys it."""
    return f"{service.type_id}_{service.unique_id or ''}"


def name_store_key(entry_id: str) -> str:
    """The store this entry's Home app names live in."""
    return NAME_STORE_KEY.format(entry_id=entry_id)


class KitbashNameStorage:
    """The ``ConfiguredName`` each service was given in the Home app."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self.store: Store[dict[str, Any]] = Store(
            hass, NAME_STORE_VERSION, name_store_key(entry_id)
        )
        # key -> {"name": the Home app's name, "default": the HA name it replaced}
        self.names: dict[str, dict[str, str]] = {}
        # The services whose Home pairing default was undone once.
        self.undone: set[str] = set()
        # Whether the store held an ``undone`` list (a store written before it holds none).
        self._has_list = False
        # key -> (characteristic, HA name), for the accessory now being served
        self._bound: dict[str, tuple[Characteristic, str]] = {}
        # (key, name) -> whether the entry took the name; None: no entry write
        self._rename: Any = None

    async def async_initialize(self) -> None:
        """Load the names this entry has been given."""
        raw = await self.store.async_load()
        if not isinstance(raw, dict):
            return
        undone = raw.get("undone")
        if isinstance(undone, list):
            self._has_list = True
            self.undone = {key for key in undone if isinstance(key, str)}
        names = raw.get("names")
        if not isinstance(names, dict):
            return
        self.names = {
            str(key): {"name": value["name"], "default": value["default"]}
            for key, value in names.items()
            if isinstance(value, dict)
            and isinstance(value.get("name"), str)
            and isinstance(value.get("default"), str)
        }

    @callback
    def bind(self, accessory: Accessory, paired: bool = False, rename: Any = None) -> None:
        """Put saved names back, and save each new one the Home app writes.

        Call once the accessory has every service, before it is served. ``paired``: whether the driver is paired now.
        ``rename(key, name)``: puts a kept name into the entry and says whether it did.
        """
        changed = False
        bound: dict[str, tuple[Characteristic, str]] = {}
        for service in accessory.services:
            char = next(
                (c for c in service.characteristics if c.display_name == CONFIGURED_NAME),
                None,
            )
            if char is None:
                continue
            key = service_key(service)
            default = char.value
            bound[key] = (char, default)
            saved = self.names.get(key)
            if saved is not None and saved["default"] == default:
                char.set_value(saved["name"], should_notify=False)
            elif saved is not None:
                # Renamed on the Home Assistant side since: that name wins.
                del self.names[key]
                changed = True
            char.setter_callback = self._setter(key, char.setter_callback)
        self._bound = bound
        self._rename = rename
        if not self._has_list:
            # The first load of a store with no list: written from now on, so a later load reads a list.
            self.undone |= first_undone(bound, paired)
            self._has_list = True
            changed = True
        if changed:
            self._save()

    def _setter(self, key: str, chained: Any) -> Any:
        @callback
        def _set(value: Any) -> Any:
            self._remember(key, value)
            return chained(value) if chained else None

        return _set

    @callback
    def _remember(self, key: str, value: Any) -> None:
        bound = self._bound.get(key)
        if bound is None or not isinstance(value, str):
            return
        char, default = bound
        word = HOME_DEFAULT_WORDS.get(char.service.display_name)
        if value == default:
            # Renamed back to the HA name: checked first, so an HA name that looks like Home's default still drops the
            # saved one. Home's default equal to the HA name is its one default.
            changed = self.names.pop(key, None) is not None
            if undoes(word, value, key in self.undone):
                self.undone.add(key)
                changed = True
            if changed:
                self._save()
            return
        if undoes(word, value, key in self.undone):
            # Home's own default, the first on this service: put back what kitbash publishes now, once.
            self.undone.add(key)
            saved = self.names.get(key)
            char.set_value(saved["name"] if saved is not None else default)
            self._save()
            return
        # A kept rename ends this service's first setup (owner, 2026-11-16): a later default-looking
        # write is the user's and is kept, even where Home wrote no default first (an Outlet added to a paired device).
        first_kept = key not in self.undone
        self.undone.add(key)
        if self._rename is not None and self._rename(key, value):
            # The entry holds it now: published from there, the store keeps no copy.
            self._bound[key] = (char, value)
            if self.names.pop(key, None) is not None or first_kept:
                self._save()
            return
        entry = {"name": value, "default": default}
        if self.names.get(key) != entry or first_kept:
            self.names[key] = entry
            self._save()

    @callback
    def async_clear(self) -> None:
        """Last controller unpaired: forget every name and every undone default, publish the HA names."""
        for char, default in self._bound.values():
            char.set_value(default, should_notify=False)
        if self.names or self.undone:
            self.names = {}
            self.undone = set()
            self._save()

    @callback
    def _save(self) -> None:
        self.store.async_delay_save(self._data_to_save, 1)

    @callback
    def _data_to_save(self) -> dict[str, Any]:
        return {"names": self.names, "undone": sorted(self.undone)}

    async def async_flush(self) -> None:
        """Write now rather than after the delay."""
        await self.store.async_save(self._data_to_save())

    async def async_remove(self) -> None:
        """Entry deleted: forget its names with it."""
        await self.store.async_remove()
