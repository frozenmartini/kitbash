"""The Add flow's steps, type-blind: the draft, page 1, the step shells of the
pages each type declares, the device menu with its same-device suggestions, and Save.

Add opens page 1 at once, for every install; with ``kitbash: dev_mode: true`` page 1's Device
type list also ends with the host's dev starts (``AddSteps.DEV_STARTS``). Save creates a ``device`` entry, published to
HomeKit. One accessory at a time (owner, 2026-11-04):

- page 1 (``add``, then ``add_more`` without Name): Name, Device type, then per type Choose device and
  Choose entity (``engine/pages.py`` draws them from ``registry.types()``). Every type has a page 2.
- the type's pages, by slot (``parts``, ``values``): ``STEP_OF`` maps a slot to its step id. Each ends with the engine's
  own switch ``remove`` (``REMOVE``, "Remove this accessory", in its box ``REMOVE_BOX``), taken out of a submitted page
  first: on, the accessory is gone and nothing else is read (``_add_removed``): nothing left goes to page 1 afresh, else
  to the device with "<Type> removed."; a name typed on page 1 stays the device's when its first accessory, the primary,
  goes. Off, a submitted page runs the type's ``pages.apply``; then the model check (``_assembly_validate`` on
  ``options.encode``), whose refusal ``pages.errors`` places; then ``pages.next``: another slot, or ``"menu"``, which
  adds the accessory, or puts back in place the one reopened from its row (same id, same position, no flash).
- the device menu (``add_menu``), the summary: one picture of the device; a row per accessory in the device's
  order (``add_a0..a15``, ``ROW_SLOTS``: its type, then its Home Assistant device's name), which opens a deep copy of
  it on its first page (``draft["editing"]`` its id; the device keeps its own until Next); a row per unused entity of
  another type on the same Home Assistant devices (``add_s0..s3``, ``SUGGESTION_SLOTS``: a light, a fan); the one
  "＋ Add switch from device" row (``add_switches``, Plan D) while the type with ``parts.suggest_switches`` (the Switch)
  finds anything not yet added, which opens one accessory of that type whose page lists all of it, off, as its
  ``pages.found`` gives it, and takes the last suggestion slot; add another; Save. A type whose ``pages`` has
  ``group`` has its accessories, two or more in the device, as one row at the first one's place ("<Type> × N"), which
  opens the one draft ``group`` makes of them (``draft["group"]`` their ids): Next puts back in place each one the
  type's ``accessories`` hands back with its id, takes out the others and appends the new; Remove takes them all
  (the Outlet's strip). One that ``accessories`` hands back with the id of an accessory of the device not on the pages
  is put back in its place (a preset switch whose Off pick the page changed). A type whose ``pages`` has ``history``
  has, before each showing of a page, the recorded history of each ``(entity, attribute)`` it names read from the
  recorder (``_add_read_history``: the values that attribute took, each entity read once per flow), which its hooks
  then see through ``ctx.recorded`` (R18: a climate's "Back to regular mode").

Configure on a saved device opens the same summary page. ``load_saved(title, options)`` makes the
draft: each part ``decoded`` in the saved order, and the draft's ``saved`` (the title and a copy of the options); any
refusal is ``device_no_configure`` and leaves the draft as it was. With ``saved`` the device's name is the title, the
primary's removal renames nothing, and nothing left opens page 1 without Name (``add_more``). The summary's lines, built
at every showing above the flash line in its style: an accessory whose own entity is gone ("<Type> · <name>: its entity
is gone. Remove it and add it again."; its page holds only the type's tile and the Remove box, and the picture leaves
it out), one locked because an entity it names is disabled or not loaded (the same shell and page; "<Type> · <name>: an
entity is disabled or not loaded. Turn it on to change this accessory."; Save stores it as saved), one with a part's entity gone ("<Type> · <device>: an entity is gone, open it to pick again."), and one sent
whose type's ``options.readd`` says so ("<Type> · <device>: its temperature range changed. After Save, ..."). Save is
refused while an entity is gone ("Not saved: <Type> · <device> still has an entity that is gone."); an accessory not
sent with Next is stored as it was, never encoded again; the saved options keep every other top-level key; equal to
what is saved, Save ends at once with no check; changed, Add's checks run. The draft without ``saved`` is the Add flow's,
every path as before.

A picture can't be redrawn while a form is open: HA draws a field's help a moment after the field, so a picture
swapped by ``visible`` collapsed the page and grew it back (owner, 2026-11-02). Each page's picture is drawn when the
page is shown.

**Public seams** (callers outside the engine, the tests included, use these, never an ``_add_*`` private): ``AddSteps.draft`` (the
draft, read and write; backed by ``_draft``), ``AddSteps.hook_context()`` (the ``ctx`` a type's hooks take),
``AddSteps.device_picture()``, ``STEP_OF`` / ``SLOT_OF``, and ``engine/pages.py``'s ``page_one_fields`` /
``page_one_placeholders`` / ``device_picture``.
"""

from __future__ import annotations

import re
from copy import deepcopy
from datetime import timedelta
from typing import Any
from uuid import uuid4

import voluptuous as vol
from homeassistant.const import CONF_NAME
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.selector import BooleanSelector

from ..assembly import suggest_parts
from ..const import (
    CONF_ACCESSORIES, CONF_OFF, CONF_OUTPUT, CONF_PRIMARY, CONF_SOURCE_ENTITIES, DATA_DEV_MODE, DOMAIN, KIND_DEVICE,
    KIND_FAN, KIND_LIGHT, MAX_ACCESSORIES, MAX_NAME_LENGTH, OUTPUT_HOMEKIT,
)
from ..model import ModelError
from ..sources import _friendly_name, describe_entities, device_entity_ids
from ..tiles import data_uri, fit
from ..types import published_kinds
from .inventory import read_device, read_entity_device
from .matching import device_name, own_name
from .pages import (
    MAIN_PICK,
    POWER_PICK,
    CONF_KIND,
    DEFAULT_NAME,
    DEVICE_PICK,
    _Divider,
    _box,
    _default,
    _line,
    _num,
    _shown,
    device_field,
    device_picture as _compose_device_picture,
    entity_field,
    lift_sections,
    modern,
    nest_suggested,
    page_one_fields,
    page_one_placeholders,
    section,
    slot_field,
    type_list,
    source_field,
    value_field,
    visible_marker,
)
from .registry import find, get, import_all, options as options_of, pages as pages_of, pictures as pictures_of, types
from .validate import validate_device

# Every type's Add-flow modules, loaded with this module (in HA's import executor), never first from the event loop.
import_all()

# Each page a type can declare, by slot, and its step id.
STEP_OF = {"parts": "add_parts", "values": "add_values"}
SLOT_OF = {step: slot for slot, step in STEP_OF.items()}
# What ``pages.next`` returns when the accessory is done: it is added and the device menu shows.
MENU = "menu"
FIRST_STEP = "add"
DEVICE_STEP = "add_menu"
SUGGESTION_SLOTS = 4
# The suggestion rows' order by type (owner, 2026-12-03, S11): light, fan; then the one "＋ Add switch from device" row
# (``SWITCHES_STEP``, Plan D D1/D4), which takes one of the ``SUGGESTION_SLOTS`` and replaces the Switch's rows.
SUGGESTION_ORDER = (KIND_LIGHT, KIND_FAN)
SWITCHES_STEP = "add_switches"
# A device accessory whose draft carries this key (a preset switch, Plan D: its ``option``) shares its source: the
# source is not "used" for page 1, a Thermostat or the Switch type's pickers (second read 2).
SHARED = "option"
# An entity id inside a stored value (a mode spec holds one after "|"): domain, dot, object id.
ENTITY_ID = re.compile(r"\b[a-z_][a-z0-9_]*\.[a-z0-9_]+\b")
# One summary row per accessory a device may hold, ``add_a0`` ....
ROW_SLOTS = MAX_ACCESSORIES
# The engine's own last field on every page of an accessory; a type never sees it.
REMOVE = "remove"
# Its box (owner, 2026-11-14): a section headed "Remove", apart from the type's switches, closed until opened; the
# switch's label is blank ("\u00a0") and its help, which HA draws under the label beside the switch, is the words in
# HA's error red. strings.json can hold no HTML (hassfest), so the help is the placeholder ``REMOVE_HELP``, filled
# here. Where HA has no sections, the switch is on the page unnested, labelled "Remove this accessory"
# (``data.remove``).
REMOVE_BOX = "remove_box"
REMOVE_HELP = "remove_help"
REMOVE_WORDS = '<font color="#db4437">Remove this accessory</font>'
# Every entity page 2 knows ahead (the main's device, and the current pick) gets its own hidden line, shown by
# 2026.11 ``visible`` as soon as its part's picker holds it: no Next needed. Any other entity is read by Next.
MAX_SLOTS = 8


def shares(acc: Any) -> bool:
    """Whether an accessory shares its source with others (``SHARED``)."""
    return isinstance(acc, dict) and acc.get(SHARED) is not None


def shared_keys(options: dict[str, Any]) -> dict[str, Any]:
    """What an accessory that shares its source keeps from its stored options when no type decodes it (its own entity
    gone, or locked): ``SHARED`` and its Off (``CONF_OFF``), so its pages still tell it from the others of that source
    and its model check passes; ``{}`` for any other."""
    option = options.get(SHARED)
    if not isinstance(option, str) or not option:
        return {}
    return {SHARED: option, CONF_OFF: deepcopy(options.get(CONF_OFF))}


class Context:
    """What a type's hook may ask the engine (``types.contract.Context``), over one flow.

    ``picked``: the one entity picked on page 1 for the accessory being started (Choose entity, page 1's dropdown, or
    a device-menu suggestion), None when a device was picked; ``parts.new_draft`` reads it. ``used()``: the device's
    accessories' entities but the one on its pages, a preset switch's source left out (``SHARED``). ``held()``: copies
    of those accessories themselves (a count of them is the device's count, third read 7). ``refused``: True while the
    engine draws a page it refused (the type's ``apply`` or the model check), so ``pages.placeholders`` can tell it
    from a page shown again."""

    source_field = staticmethod(source_field)
    slot_field = staticmethod(slot_field)
    value_field = staticmethod(value_field)
    visible_marker = staticmethod(visible_marker)
    num = staticmethod(_num)
    shown = staticmethod(_shown)
    line = staticmethod(_line)
    default = staticmethod(_default)
    box = staticmethod(_box)
    section = staticmethod(section)
    Divider = _Divider

    def __init__(self, flow: Any) -> None:
        self._flow = flow
        self.hass = flow.hass
        self.states = flow.hass.states
        self.picked = getattr(flow, "_add_picked", None)
        self.refused = False

    @property
    def modern(self) -> bool:
        return modern()

    def attrs(self, entity_id: str) -> dict[str, Any]:
        return self._flow._add_attrs(entity_id)

    def name(self, entity_id: str) -> str:
        return self._flow._add_name(entity_id)

    def device_of(self, entity_id: str | None) -> Any:
        return read_entity_device(self.hass, entity_id)

    def read(self, entity_id: str | None) -> Any:
        device = self.device_of(entity_id)
        return read_device(self.hass, device.id) if device else None

    def candidates(self, draft: dict[str, Any], part: str) -> list[str]:
        return self._flow._add_candidates(draft, part)

    def recorded(self, entity_id: str, attribute: str) -> frozenset | None:
        """The values ``attribute`` of ``entity_id`` took in the recorder's kept history, as read before this page
        was drawn (``AddSteps._add_read_history``); ``None`` when not read: no recorder, or the read failed."""
        return getattr(self._flow, "_add_recorded", {}).get((entity_id, attribute))

    def used(self) -> list[str]:
        """The entity ids of the device's accessories other than the one on its pages: a reopened copy's own
        accessory, matched by id, is left out (a reopened group's, all of them); a new accessory is not in the device
        yet. A preset switch's source is not used (second read 2): another accessory may take it."""
        return [acc["entity"] for acc in self.held() if not shares(acc)]

    def held(self) -> list[dict[str, Any]]:
        """Copies of the device's accessories other than the one on its pages (matched as ``used()`` matches them),
        in the device's order."""
        draft = self._flow._add_draft()
        mine = self._flow._add_editing_ids(draft)
        return [deepcopy(acc) for acc in draft.get("accessories") or () if acc.get("id") not in mine]

    def gone(self, entity_id: str | None) -> bool:
        """Home Assistant has neither a state nor an entity-registry entry for it. An entity that
        is ``unavailable`` (a state), or disabled (a registry entry and no state), is not gone; an empty id is not."""
        if not entity_id:
            return False
        return self.hass.states.get(entity_id) is None and er.async_get(self.hass).async_get(entity_id) is None


class AddSteps:
    _draft: dict[str, Any] | None = None
    # The host's dev-only starts on page 1: value -> (label, step id). Offered after the registered types only with dev
    # mode on and only on page 1 (not ``add_more``); picking one opens ``async_step_<step id>``. The
    # label is shown as written. The engine names none: the host flow fills this.
    DEV_STARTS: dict[str, tuple[str, str]] = {}

    def _add_enabled(self) -> bool:
        return bool(self.hass.data.get(DOMAIN, {}).get(DATA_DEV_MODE))

    def _add_dev_starts(self, first: bool) -> dict[str, tuple[str, str]]:
        """The dev starts page 1 offers: the host's table with dev mode on, on the first page; else none."""
        return dict(self.DEV_STARTS) if first and self._add_enabled() else {}

    # --- the draft ---

    @property
    def draft(self) -> dict[str, Any] | None:
        """The draft device: ``accessories``, ``current`` (the accessory on its pages), ``flash``, ``suggestions``."""
        return self._draft

    @draft.setter
    def draft(self, value: dict[str, Any] | None) -> None:
        self._draft = value

    def hook_context(self) -> Context:
        """The ``ctx`` a type's hooks take.

        Never named ``context``: Home Assistant's ``FlowHandler`` has a ``context`` attribute and its flow manager sets
        ``flow.context = {...}`` on every flow, which would hide a method of that name (``TypeError``: a dict is not
        callable)."""
        return Context(self)

    def _add_draft(self) -> dict[str, Any]:
        if self._draft is None:
            self._draft = {"accessories": [], "current": None, "flash": "", "editing": None, "named": False}
        return self._draft

    def _add_used(self) -> list[str]:
        """The entities page 1 refuses as already in the device: every accessory's own, a preset switch's source left
        out (``SHARED``: a Thermostat may still take a climate whose presets are switches, second read 2)."""
        draft = self._add_draft()
        held = [*draft["accessories"], *([draft["current"]] if draft["current"] else [])]
        return [acc["entity"] for acc in held if not shares(acc)]

    def _add_attrs(self, entity_id: str) -> dict[str, Any]:
        state = self.hass.states.get(entity_id)
        return dict(state.attributes) if state else {}

    def _add_name(self, entity_id: str) -> str:
        return fit(self._add_attrs(entity_id).get("friendly_name") or entity_id, MAX_NAME_LENGTH)

    def _add_sources(self, kind: str, picked: list[str]) -> tuple[str | None, list[str]]:
        """The device builder's "Choose entities": one entity brings its whole device (and its child devices),
        several are the exact set; a device picked brings its entities. The accessory's own entity (the type's
        ``MAIN``) is found in the type's own order when its parts declare one (``parts.find_main(ctx, entity_ids,
        picked)``, given the one entity picked, None for a device); else, or when that finds none, it is the one
        picked when it fits (only without a ``find_main``), else matched from them as the builder does; then the
        type's fallback role. Entities of the type's ``own_domain`` are accessories of their own and are left out.
        The one entity picked is kept for ``Context.picked``. A ``ModelError`` from ``find_main`` (the type refuses
        the pick) reaches the caller."""
        parts = get(kind).parts
        main_part = parts.MAIN
        ids: list[str] = []
        for value in dict.fromkeys(picked):
            ids += (device_entity_ids(self.hass, value.removeprefix(DEVICE_PICK))
                    if value.startswith(DEVICE_PICK) else [value])
        ids = list(dict.fromkeys(ids))
        one = picked[0] if len(picked) == 1 and not picked[0].startswith(DEVICE_PICK) else None
        self._add_picked = one
        if one:
            entry = er.async_get(self.hass).async_get(ids[0])
            if entry and entry.device_id:
                ids += [eid for eid in device_entity_ids(self.hass, entry.device_id) if eid not in ids]
        finder = getattr(parts, "find_main", None)
        main = finder(self.hook_context(), ids, one) if finder else None
        if main is None and finder is None and one and one.split(".", 1)[0] in main_part.domains:
            main = one
        elif main is None:
            suggested, _ = suggest_parts(kind, describe_entities(self.hass, ids))
            main = suggested.get(main_part.role) or None
            if main is None:
                # Two mains on one device tie, and the builder's matching leaves a tie blank: take the first not yet
                # used, so each can be added in turn (one device may have two climates).
                used = self._add_used()
                main = next((eid for eid in ids if eid.startswith(main_part.domains[0] + ".") and eid not in used),
                            None)
            if main_part.fallback and main is None:
                # No main of its domains: the fallback role's match, else the first the type says is like it.
                main = suggested.get(main_part.fallback) or next(
                    (eid for eid in ids if parts.fallback_like(self.hook_context(), eid)), None)
        if main is None:
            return None, ids
        own = main_part.own_domain
        others = [eid for eid in ids if eid != main and not (own and eid.startswith(own + "."))]
        return main, [main, *others]

    def _add_candidates(self, acc: dict[str, Any], part: str) -> list[str]:
        """The entities whose details and pickers are on the page ahead: the main's device's entities of the part's
        domains that the type says can fill it, then any other pick.

        The order stays put from one showing to the next, so a field keeps its entity."""
        current = acc["sources"].get(part)
        if not modern():
            return [current] if current else []  # older HA can't hide them: only the current one
        parts = get(acc["kind"]).parts
        domains = parts.ADD_DOMAINS[part]
        ctx = self.hook_context()
        found = list(acc["slots"].get(part, []))
        for entity_id in acc["source_entities"]:
            domain = entity_id.split(".", 1)[0]
            if entity_id in found or domain not in domains or not parts.can_fill(ctx, part, entity_id):
                continue
            found.append(entity_id)
        if current and current not in found:
            found.append(current)
        found = found[:MAX_SLOTS]
        if current and current not in found:
            found[-1] = current  # past the cap the current pick still gets its fields
        return found

    def _add_new(self, kind: str, entity_id: str, sources: list[str]) -> dict[str, Any]:
        """A new accessory: the engine's shell, then the type's keys (``parts.new_draft``)."""
        acc: dict[str, Any] = {"id": uuid4().hex, "kind": kind, "entity": entity_id, "name": self._add_name(entity_id),
                               "sources": {}, "source_entities": sources, "values": {}, "slots": {}}
        acc.update(get(kind).parts.new_draft(self.hook_context(), entity_id, sources))
        return acc

    def decoded(self, part: dict[str, Any]) -> dict[str, Any]:
        """One saved part (``{"id", "name", "kind", "options", "single_service", "basic_profile"}``) as an accessory
        of the draft: the engine's shell, then the keys the type's ``options.decode`` gives for
        its stored options, marked ``added``, with ``saved`` a deep copy of the part. An own entity that is gone
        (``Context.gone``) gives the shell marked ``main_gone`` and calls nothing else of the type; so does an entity the
        options name that is disabled or not loaded (``_unread``), the shell also marked ``locked``. A shell of an
        accessory that shares its source keeps its ``SHARED`` key and its Off (``shared_keys``). For a type that
        declares ``rings`` and ``watched``, each of its slots has the record of a showing with no ring, so the page opens
        as a later showing. The draft is neither read nor changed; the accessory is returned.

        A ``ModelError`` ``device_no_configure`` refuses a part whose kind no type registers, one not stored with
        ``single_service`` and ``basic_profile`` both true, and whatever the type refuses (any ``ModelError`` of its
        ``main``, ``decode`` or ``parts.new_draft`` leaves under that code)."""
        refusal = ModelError("device_no_configure", "this accessory cannot be turned back into its pages")
        if (not isinstance(part, dict) or find(part.get("kind")) is None
                or part.get("single_service") is not True or part.get("basic_profile") is not True
                or not isinstance(part.get("options"), dict)):
            raise refusal
        try:
            return self._decoded(part)
        except ModelError as err:
            raise refusal from err

    def _decoded(self, part: dict[str, Any]) -> dict[str, Any]:
        kind, ctx = part["kind"], self.hook_context()
        saved_options = options_of(kind)
        main = saved_options.main(part["options"])
        if not isinstance(main, str) or not main:  # no own entity: refused before anything reads or hashes it
            raise ModelError("device_no_configure", "no own entity in the stored options")
        acc: dict[str, Any] = {"id": part["id"], "kind": kind, "entity": main, "name": part["name"], "sources": {},
                               "source_entities": [main], "values": {}, "slots": {}}
        # A preset switch's shell keeps its option and Off (``shared_keys``): two of one source must not collide on one
        # page-2 key, and a shell checked as a plain switch over a climate or a dropdown would be refused.
        if ctx.gone(main):
            acc.update({"main_gone": True, "added": True, "saved": deepcopy(part), **shared_keys(part["options"])})
            return acc
        if self._unread(part["options"], getattr(saved_options, "IGNORED_KEYS", ())):  # kept as saved until it is back
            acc.update({"main_gone": True, "locked": True, "added": True, "saved": deepcopy(part),
                        **shared_keys(part["options"])})
            return acc
        acc.update(saved_options.decode(ctx, deepcopy(part["options"]), self._decoded_sources(kind, main)))
        # a type's ``new_draft`` may set ``name``: the saved name, id, kind and own entity win
        acc.update({"id": part["id"], "kind": kind, "entity": main, "name": part["name"], "added": True,
                    "saved": deepcopy(part)})
        pages = pages_of(kind)
        rings, watched = getattr(pages, "rings", None), getattr(pages, "watched", None)
        if rings is not None and watched is not None:
            acc["shown"] = {slot: {"rings": [], "watched": deepcopy(dict(watched(ctx, slot, acc)))}
                            for slot in pages.slots(acc)}
        return acc

    def _unread(self, options: dict[str, Any], ignored: Any = ()) -> bool:
        """Whether an entity the stored options name (``source_entities``, the device's entities at Add, left out, and
        the keys in ``ignored``, the type's ``options.IGNORED_KEYS``, which it never reads) is disabled or not loaded:
        an entity-registry entry and no state. Not gone, but today's device cannot be read through it, so the accessory
        is kept as saved and locked; its page is the engine's. Ids inside a mode spec count."""
        found: list[str] = []

        def walk(value: Any) -> None:
            if isinstance(value, str):
                found.extend(ENTITY_ID.findall(value))
            elif isinstance(value, dict):
                for item in value.values():
                    walk(item)
            elif isinstance(value, (list, tuple)):
                for item in value:
                    walk(item)

        walk({key: value for key, value in options.items() if key != CONF_SOURCE_ENTITIES and key not in ignored})
        registry = er.async_get(self.hass)
        return any(self.hass.states.get(eid) is None and registry.async_get(eid) is not None for eid in found)

    def _decoded_sources(self, kind: str, main: str) -> list[str]:
        """What ``_add_sources`` gathers for one picked entity: the entity, then its device's entities (child devices
        too, each id once), the type's ``own_domain`` ones other than the entity left out."""
        ids = [main]
        entry = er.async_get(self.hass).async_get(main)
        if entry and entry.device_id:
            ids += [eid for eid in device_entity_ids(self.hass, entry.device_id) if eid not in ids]
        own = get(kind).parts.MAIN.own_domain
        return [main, *(eid for eid in ids if eid != main and not (own and eid.startswith(own + ".")))]

    def load_saved(self, title: str, options: Any) -> None:
        """A saved device (a ``device`` entry's title and options) as the draft the summary page draws: each part ``decoded``, in the saved order, and ``saved`` = ``{"title", "options"}`` (a deep copy).

        ``ModelError`` ``device_no_configure`` when ``validate_device`` refuses the options, when the primary is not
        the first part, or when ``decoded`` refuses a part; the draft is then left as it was."""
        refusal = ModelError("device_no_configure", "this device cannot be turned back into its pages")
        try:
            parts = validate_device(options)
            if options.get(CONF_PRIMARY) != parts[0]["id"]:
                raise ModelError("device_no_configure", "the primary is not the first part")
            accessories = [self.decoded(part) for part in parts]
        except ModelError as err:
            raise refusal from err
        self._draft = {"accessories": accessories, "current": None, "flash": "", "editing": None, "named": False,
                       "saved": {"title": title, "options": deepcopy(dict(options))}}

    def _add_device_name(self) -> str:
        """The device's name: the saved title for a saved device, else the name a group of two or more
        that started the device gave it (``draft["title"]``), else the first accessory's name (at Add, the first
        accessory's name is the device's), else page 1's default."""
        draft = self._add_draft()
        saved = draft.get("saved")
        if saved is not None:
            return saved["title"]
        if draft.get("title"):
            return draft["title"]
        return draft["accessories"][0]["name"] if draft["accessories"] else DEFAULT_NAME

    def _add_part_options(self, acc: dict[str, Any]) -> dict[str, Any]:
        """One accessory's stored options, as the device builder stores a component's (the type's ``encode``)."""
        return options_of(acc["kind"]).encode(self.hook_context(), acc)

    # --- the device picture and the same-device suggestions ---

    def device_picture(self) -> str:
        """The device menu's picture of the draft's accessories (``engine/pages.py``), named with the device's name.
        An accessory whose own entity is gone (``main_gone``) is left out; when none is left, the picture is the first
        accessory's type tile. The strip sorts by the names Save will store (``_add_names``)."""
        ctx, accessories, name = self.hook_context(), self._add_draft()["accessories"], self._add_device_name()
        kept = [(acc, saved) for acc, saved in zip(accessories, self._add_names(accessories), strict=True)
                if not acc.get("main_gone")]
        if not kept:
            return pictures_of(accessories[0]["kind"]).tile(ctx, name)
        return _compose_device_picture(ctx, [acc for acc, _ in kept], name=name, names=[saved for _, saved in kept])

    def _add_device_ids(self) -> list[str]:
        """The Home Assistant devices of the accessories so far (each one's own entity's), each once."""
        entities = er.async_get(self.hass)
        device_ids: list[str] = []
        for acc in self._add_draft()["accessories"]:
            entry = entities.async_get(acc["entity"])
            if entry and entry.device_id and entry.device_id not in device_ids:
                device_ids.append(entry.device_id)
        return device_ids

    def _add_suggestions(self) -> list[dict[str, str]]:
        """The device menu's suggestion rows, at most ``SUGGESTION_SLOTS``: unused entities of a type's
        ``suggest_domains`` on the same Home Assistant devices as the accessories so far (a fan, a light; a climate is
        never suggested), duplicates and any used, disabled or hidden one dropped, sorted by type
        (``SUGGESTION_ORDER``), the registry's order within, then cut. The "＋ Add switch from device" row is not one of
        these (``_add_switches_found``); while it shows, it takes the last slot."""
        type_of = {domain: type_.id for type_ in types() for domain in type_.parts.MAIN.suggest_domains}
        entities, devices = er.async_get(self.hass), dr.async_get(self.hass)
        used = set(self._add_used())
        device_ids = self._add_device_ids()
        kept, seen = [], set()
        for entry in entities.entities.values():
            domain = entry.entity_id.split(".")[0]
            if (entry.device_id not in device_ids or domain not in type_of or entry.entity_id in used
                    or entry.entity_id in seen or entry.disabled_by or getattr(entry, "hidden_by", None)):
                continue
            seen.add(entry.entity_id)
            device = devices.async_get(entry.device_id)
            kept.append(self._add_suggestion(type_of[domain], entry.entity_id, device_name(device)))
        kept.sort(key=lambda item: SUGGESTION_ORDER.index(item["kind"]) if item["kind"] in SUGGESTION_ORDER
                  else len(SUGGESTION_ORDER))
        return kept[:SUGGESTION_SLOTS]

    def _add_switches_found(self) -> tuple[str, list[dict[str, Any]]] | None:
        """What the "＋ Add switch from device" row offers (Plan D, D1, D10): the type whose ``parts`` has
        ``suggest_switches`` (the Switch), and what that hook finds, given the devices of the accessories so far, for
        each accessory whose own entity is not gone its entities (``_add_entities_of``) and its device (the scene and
        script lookups), and every accessory with its entities. None when no type has the hook."""
        type_ = next((type_ for type_ in types() if hasattr(type_.parts, "suggest_switches")), None)
        if type_ is None:
            return None
        entities = er.async_get(self.hass)
        accessories = self._add_draft()["accessories"]
        held = [(acc, self._add_entities_of(acc)) for acc in accessories]
        lookups = []
        for acc, names in held:
            if acc.get("main_gone"):
                continue
            entry = entities.async_get(acc["entity"])
            lookups.append((names, [entry.device_id] if entry and entry.device_id else []))
        return type_.id, type_.parts.suggest_switches(self.hook_context(), self._add_device_ids(), lookups, held)

    def _add_suggestion(self, kind: str, entity_id: str, device: str | None) -> dict[str, str]:
        """One suggestion row: the type it is added as, the entity, its own name (``own_name``: less its device's name,
        which the row's "From <device>" line already says, so the label fits a phone's one line; owner, 2026-12-09),
        and the device the row says it is from."""
        full = self._add_attrs(entity_id).get("friendly_name") or entity_id
        return {"kind": kind, "entity": entity_id, "name": fit(own_name(full, device), MAX_NAME_LENGTH),
                "device": device or "this device"}

    def _add_entities_of(self, acc: dict[str, Any]) -> list[str]:
        """Every entity of one accessory: its own, then each its stored options name (the device's ``source_entities``
        left out; an id inside a mode spec counts), each once. An accessory of a saved device not sent with Next is
        read from its saved part's options, never encoded again (as ``_add_parts`` stores it), the type's
        ``IGNORED_KEYS`` left out as ``_unread`` leaves them; any other from ``_add_part_options``."""
        found = [acc["entity"]]

        def walk(value: Any) -> None:
            if isinstance(value, str):
                found.extend(ENTITY_ID.findall(value))
            elif isinstance(value, dict):
                for item in value.values():
                    walk(item)
            elif isinstance(value, (list, tuple)):
                for item in value:
                    walk(item)

        if "saved" in acc and not acc.get("sent"):
            options, ignored = acc["saved"]["options"], getattr(options_of(acc["kind"]), "IGNORED_KEYS", ())
        else:
            options, ignored = self._add_part_options(acc), ()
        walk({key: value for key, value in options.items() if key != CONF_SOURCE_ENTITIES and key not in ignored})
        return list(dict.fromkeys(found))

    # --- page 1 ---

    async def async_step_add(self, user_input: dict[str, Any] | None = None):
        """New device, page 1: Name, Device type, then a device or an entity."""
        if user_input is None:
            self._draft = None
        return await self._add_kind_form(FIRST_STEP, user_input)

    async def async_step_add_more(self, user_input: dict[str, Any] | None = None):
        """The next accessory: page 1 without Name."""
        return await self._add_kind_form("add_more", user_input)

    async def _add_accessory(self, acc: dict[str, Any]):
        """Check the accessory as the builder's review does, add it, and show the device. An accessory reopened from
        its row (``draft["editing"]``) replaces the device's own at its place, with no flash; one of a saved
        device (it holds ``saved``) is marked ``sent`` and its ``gone`` list dropped.

        A type whose ``pages`` has ``accessories`` adds what that hook gives: ``_add_accessories``."""
        if getattr(pages_of(acc["kind"]), "accessories", None) is not None:
            return await self._add_accessories(acc)
        self._assembly_validate(acc["kind"], acc["name"], self._add_part_options(acc))
        draft = self._add_draft()
        acc["added"] = True
        accessories = draft["accessories"]
        if (index := self._add_editing_index(draft)) is not None:
            self._add_put_back(accessories, index, acc)
            draft["flash"] = ""
        else:
            accessories.append(acc)
            draft["flash"] = "" if len(accessories) == 1 else f"{get(acc['kind']).label} added."
        self._add_done_editing(draft)
        return await self.async_step_add_menu()

    async def _add_accessories(self, acc: dict[str, Any]):
        """The draft on its pages as the accessories its type's ``pages.accessories(ctx, draft)`` gives, in their order,
        each model-checked first (a refusal reaches ``_add_page``, nothing added). A new draft: all appended; the
        flash is "<Type> added." for one and "N <Type>s added." for more, none when they are the device's first, as
        today; a group of two or more that starts an empty Add draft gives the device the page's name, ``acc["name"]``
        (``draft["title"]``). A reopened one (``draft["editing"]``): the one carrying the reopened id replaces it in
        place (``sent`` and ``gone`` as ``_add_accessory``), the others are appended; when none carries its id, it
        leaves its place as ``_add_removed`` takes one out (a name typed on page 1 moves to the next first, unless the
        device has a ``title``; when it was the device's only accessory and two or more come in, they keep that name as
        the device's ``title``), and the others are appended; no flash. A reopened group (``draft["group"]``): each
        one carrying the id of one of the group is put back at that one's place, the group's others leave as Remove
        takes one out (the last first), and the rest are appended; no flash. A reopened one (an accessory's or a group's)
        for which the type gives none leaves as the Remove box takes it: ``_add_removed``, nothing else."""
        made = pages_of(acc["kind"]).accessories(self.hook_context(), acc)
        for one in made:
            self._assembly_validate(one["kind"], one["name"], self._add_part_options(one))
        draft = self._add_draft()
        accessories = draft["accessories"]
        # One carrying the id of an accessory of the device not on the pages (a preset switch whose source's "Off
        # sends" the page changed, third read 12) goes back in its place; the rest is the draft's.
        mine = self._add_editing_ids(draft)
        others = {held["id"]: index for index, held in enumerate(accessories) if held.get("id") not in mine}
        for one in made:
            if one["id"] in others:
                one["added"] = True
                self._add_put_back(accessories, others[one["id"]], one)
        made = [one for one in made if one["id"] not in others]
        if not made and mine:
            return await self._add_removed()
        label = get(acc["kind"]).label
        for one in made:
            one["added"] = True
        if (group := self._add_group(draft)) is not None:
            self._add_put_back_group(draft, group, made)
            draft["flash"] = ""
        elif (index := self._add_editing_index(draft)) is not None:
            editing = draft["editing"]
            mine = next((one for one in made if one["id"] == editing), None)
            if mine is not None:
                self._add_put_back(accessories, index, mine)
            else:
                gone = self._add_take_out(draft, index)
                if (not accessories and len(made) >= 2 and draft.get("named") and not draft.get("title")
                        and draft.get("saved") is None):
                    # The device's only accessory, named on page 1, became a group: the group keeps that name, as a
                    # new group starting the device does.
                    draft["title"] = gone["name"]
            accessories.extend(one for one in made if one is not mine)
            draft["flash"] = ""
        else:
            first = not accessories
            accessories.extend(made)
            if first and len(made) >= 2 and draft.get("saved") is None:
                draft["title"] = acc["name"]
            draft["flash"] = "" if first else (f"{label} added." if len(made) == 1 else f"{len(made)} {plural(label)} added.")
        self._add_done_editing(draft)
        return await self.async_step_add_menu()

    def _add_put_back_group(self, draft: dict[str, Any], group: list[str], made: list[dict[str, Any]]) -> None:
        """A reopened group's accessories back in the device: each of ``made`` carrying a group id at that one's
        place (``_add_put_back``); the group's others taken out, the last first, so a name typed on page 1 moves to the
        next first as Remove moves it; then the rest of ``made`` appended. When the group was the whole device, all of
        it left and two or more come in, they keep a name typed on page 1 as the device's ``title``, as a reopened
        accessory does. So does any device whose first, named on page 1, leaves while others stay: the name is
        the device's ``title`` and moves onto no other, whose page-3 name is kept."""
        accessories = draft["accessories"]
        back = {one["id"]: one for one in made if one["id"] in group}
        for index, held in enumerate(accessories):
            if held.get("id") in back:
                self._add_put_back(accessories, index, back[held["id"]])
        leaving = [index for index, held in enumerate(accessories) if held.get("id") in group and held["id"] not in back]
        new = [one for one in made if one["id"] not in back]
        if (0 in leaving and (len(accessories) > len(leaving) or len(new) >= 2) and draft.get("named")
                and not draft.get("title") and draft.get("saved") is None):
            draft["title"] = accessories[0]["name"]
        for index in reversed(leaving):
            self._add_take_out(draft, index)
        accessories.extend(new)

    @staticmethod
    def _add_done_editing(draft: dict[str, Any]) -> None:
        """No accessory on its pages any more: ``current``, ``editing`` and a reopened group cleared."""
        draft["current"] = draft["editing"] = None
        draft.pop("group", None)

    @staticmethod
    def _add_group(draft: dict[str, Any]) -> list[str] | None:
        """The ids of the group whose row was reopened (``draft["group"]``, set with ``editing``), else None."""
        if draft.get("editing") is None:
            return None
        return draft.get("group") or None

    @classmethod
    def _add_editing_ids(cls, draft: dict[str, Any]) -> set[str]:
        """The ids of the device's accessories on the pages: a reopened group's, a reopened accessory's, else none."""
        if (group := cls._add_group(draft)) is not None:
            return set(group)
        return set() if draft.get("editing") is None else {draft["editing"]}

    @staticmethod
    def _add_editing_index(draft: dict[str, Any]) -> int | None:
        """The position in the device of the accessory reopened from its row (``draft["editing"]``, its id), or None
        when none is: a new accessory, or a draft set through ``draft``, which may lack the engine's own keys."""
        editing = draft.get("editing")
        if editing is None:
            return None
        return next((index for index, held in enumerate(draft["accessories"]) if held.get("id") == editing), None)

    @staticmethod
    def _add_put_back(accessories: list[dict[str, Any]], index: int, acc: dict[str, Any]) -> None:
        """A reopened accessory back at its place; one of a saved device (it holds ``saved``) is marked ``sent`` and
        its ``gone`` list dropped, but a locked one, which is stored as it was saved."""
        if "saved" in acc and not acc.get("locked"):
            acc["sent"] = True
            acc.pop("gone", None)
        accessories[index] = acc

    @staticmethod
    def _add_take_out(draft: dict[str, Any], index: int) -> dict[str, Any]:
        """The accessory at ``index`` out of the device, returned. When it was the first and others are left, the next
        is the primary and keeps a name typed on page 1, unless a group gave the device its name
        (``draft["title"]``)."""
        accessories = draft["accessories"]
        gone = accessories.pop(index)
        if index == 0 and accessories and draft.get("named") and not draft.get("title"):
            accessories[0]["name"] = gone["name"]
        return gone

    async def _add_removed(self):
        """Remove on, then Next: the accessory on its page is gone, nothing else on the page read. One being
        changed leaves the device; when that was the first, the next is the primary and keeps a name typed on page 1, unless a group of two or more gave the device its name (``draft["title"]``). Nothing left: page 1, as a new device opens it (a saved device: page 1 without Name, the draft kept); else the device, flashed "<Type> removed.". A reopened group: every one of
        it leaves, the last first, and the flash is "N <Type>s removed."."""
        draft = self._add_draft()
        acc, accessories = draft["current"], draft["accessories"]
        mine = self._add_editing_ids(draft)
        group = self._add_group(draft)
        self._add_done_editing(draft)
        for index in reversed([index for index, held in enumerate(accessories) if held.get("id") in mine]):
            self._add_take_out(draft, index)
        if not accessories:
            return await (self.async_step_add_more() if draft.get("saved") is not None else self.async_step_add())
        label = get(acc["kind"]).label
        draft["flash"] = f"{len(group)} {plural(label)} removed." if group and len(group) >= 2 else f"{label} removed."
        return await self.async_step_add_menu()

    def _add_first_page(self, acc: dict[str, Any]) -> str:
        """The slot an accessory opens on: every type has a page 2 (``slots`` is never empty). One
        whose own entity is gone opens the type's first declared slot, ``slots`` not called."""
        if acc.get("main_gone"):
            return pages_of(acc["kind"]).PAGES[0]
        return pages_of(acc["kind"]).slots(acc)[0]

    async def _add_show(self, slot: str):
        return await getattr(self, f"async_step_{STEP_OF[slot]}")()

    def _add_pick_among(self, user_input: dict[str, Any] | None) -> list[str]:
        """A device picked for a type with ``MAIN.pick_among`` that holds two or more unused mains (owner, 2026-11-07:
        a thermostat's climates): those, by name, for page 1's dropdown; else nothing."""
        kind = (user_input or {}).get(CONF_KIND)
        type_ = find(kind)
        main_part = type_.parts.MAIN if type_ else None
        device = user_input.get(device_field(kind)) if main_part and main_part.pick_among else None
        if not device:
            return []
        used = self._add_used()
        mains = sorted((eid for eid in device_entity_ids(self.hass, device)
                        if eid.startswith(main_part.domains[0] + ".") and eid not in used),
                       key=lambda eid: _friendly_name(self.hass, eid).casefold())
        return mains if len(mains) > 1 else []

    # The device whose "Power switch" dropdown page 1 last drew, as ``(kind, device id)``: a Next on that same device
    # with the dropdown still empty is refused on it; the first showing for a device is not.
    _add_power_asked: tuple[str, str] | None = None

    def _add_power_among(self, user_input: dict[str, Any] | None) -> list[str]:
        """A device picked for a type whose ``parts`` has the optional ``power_among(ctx, entity_ids)`` hook: what the
        hook gives for the device's entities, less what the device being built uses, by name, for page 1's "Power
        switch" dropdown (owner, 2026-11-16); else nothing."""
        kind = (user_input or {}).get(CONF_KIND)
        type_ = find(kind)
        hook = getattr(type_.parts, "power_among", None) if type_ else None
        device = user_input.get(device_field(kind)) if hook else None
        if not device:
            return []
        used = self._add_used()
        return sorted((eid for eid in dict.fromkeys(hook(self.hook_context(), device_entity_ids(self.hass, device)))
                       if eid not in used),
                      key=lambda eid: _friendly_name(self.hass, eid).casefold())

    async def _add_kind_form(self, step_id: str, user_input: dict[str, Any] | None):
        among = self._add_pick_among(user_input)
        if among and user_input.get(MAIN_PICK) in among:
            # Next with one picked goes on as if it had been picked in Choose entity.
            kind = user_input[CONF_KIND]
            rest = {key: value for key, value in user_input.items() if key not in (device_field(kind), MAIN_PICK)}
            return await self._add_kind_form(step_id, {**rest, entity_field(kind): user_input[MAIN_PICK]})
        power = [] if among else self._add_power_among(user_input)  # never both dropdowns
        errors: dict[str, str] = {}
        if power:
            kind = user_input[CONF_KIND]
            if user_input.get(POWER_PICK) in power:
                # Next with one picked goes on as if it had been picked in Choose entity, as the Climate dropdown does.
                self._add_power_asked = None
                rest = {key: value for key, value in user_input.items()
                        if key not in (device_field(kind), MAIN_PICK, POWER_PICK)}
                return await self._add_kind_form(step_id, {**rest, entity_field(kind): user_input[POWER_PICK]})
            asked = (kind, user_input[device_field(kind)])
            if self._add_power_asked == asked:
                errors[POWER_PICK] = "add_pick_power"
            self._add_power_asked = asked
        else:  # no dropdown this time: the next one drawn, for any device, is a first showing
            self._add_power_asked = None
        no_type = None  # the type whose main the pick did not hold: add_no_type's {type}
        first = step_id == FIRST_STEP
        dev_starts = self._add_dev_starts(first)
        if user_input is not None and not among and not power:
            kind = user_input.get(CONF_KIND)
            if isinstance(kind, str) and kind in dev_starts:  # a submitted type may be anything (``find``)
                # A dev start opens the host's own step; the page's Name is not used.
                return await getattr(self, f"async_step_{dev_starts[kind][1]}")()
            type_ = find(kind)
            # Older HA shows both dropdowns, and both may hold a pick: the device wins.
            field = next((field for field in (device_field(kind), entity_field(kind)) if user_input.get(field)),
                         None) if type_ else None
            if type_ is None:
                errors[CONF_KIND] = "add_pick_type"
            elif field is None:
                errors[device_field(kind)] = "add_pick_either"
            else:
                pick = user_input[field]
                try:
                    main, sources = self._add_sources(kind, [DEVICE_PICK + pick if field == device_field(kind)
                                                             else pick])
                except ModelError as err:  # the type's ``find_main`` refused the pick (its code on the field)
                    errors[field] = err.code
                    if err.code == "add_no_type":  # its message names the type, as the engine's own refusal does
                        no_type = kind
                else:
                    if main in self._add_used():
                        errors[field] = "add_device_used"
                    elif main:
                        acc = self._add_new(kind, main, sources)
                        if first:  # whether a name was typed, set afresh each time page 1 starts the device
                            typed = str(user_input.get(CONF_NAME) or "").strip()
                            if typed:
                                acc["name"] = fit(typed, MAX_NAME_LENGTH)
                            self._add_draft()["named"] = bool(typed)
                        self._add_draft().update(current=acc, editing=None)
                        self._add_draft().pop("group", None)
                        return await self._add_show(self._add_first_page(acc))
                    else:
                        errors[field] = "add_no_type"
                        no_type = kind
        used = self._add_used()
        fields = page_one_fields(first, used, user_input,
                                 [{"value": eid, "label": _friendly_name(self.hass, eid)} for eid in among],
                                 dev_starts=dev_starts,
                                 power_among=[{"value": eid, "label": _friendly_name(self.hass, eid)} for eid in power])
        name = self._add_device_name()
        suggested = {**(user_input or {}), **({MAIN_PICK: among[0]} if among else {})}
        if power:  # starts empty: a written value is picked, never guessed
            suggested.pop(POWER_PICK, None)
        return self.async_show_form(
            step_id=step_id,
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), suggested),
            errors=errors,
            description_placeholders=page_one_placeholders(self.hook_context(), first, name, no_type),
            last_step=False,
        )

    # --- the type's pages, one shell per slot ---

    async def _add_page(self, slot: str, user_input: dict[str, Any] | None):
        """One of the current accessory's pages: the submitted form into the draft (``pages.apply``, a section's values
        lifted to the top level), the model check, then the next page or the device; else the page drawn
        (``pages.rows``, its flat suggested values nested under each section's key, then ``pages.placeholders``).

        Shown again: a type whose ``pages`` declares both ``rings`` and ``watched`` has each
        drawn showing recorded in the accessory's draft, ``draft["shown"][slot]``, after its placeholders are built.
        A submit nothing refused shows the same slot again when that showing had a ring or a watched pick changed;
        otherwise ``pages.next`` decides. A type with neither hook, or one, routes as before."""
        acc = self._add_draft()["current"]
        if acc is None:
            return await self.async_step_add_menu()
        pages = pages_of(acc["kind"])
        if slot not in pages.PAGES:
            return await self.async_step_add_menu()
        if acc.get("main_gone"):
            return await self._add_gone_page(slot, acc, user_input)
        ctx = self.hook_context()
        rings, watched = getattr(pages, "rings", None), getattr(pages, "watched", None)
        recorded = rings is not None and watched is not None
        errors: dict[str, str] = {}
        if user_input is not None:
            user_input = lift_sections(dict(user_input))  # a section's values at the top level, the Remove box's too
            if user_input.pop(REMOVE, False):  # taken out first: on, nothing else on the page is read
                return await self._add_removed()
            errors = pages.apply(ctx, slot, acc, user_input)
            if not errors:
                shown = (acc.get("shown") or {}).get(slot) or {"rings": [], "watched": {}}
                again = recorded and (bool(shown["rings"]) or watched(ctx, slot, acc) != shown["watched"])
                after = slot if again else pages.next(slot, acc)
                try:
                    if after == MENU:
                        return await self._add_accessory(acc)
                    self._assembly_validate(acc["kind"], acc["name"], self._add_part_options(acc))
                except ModelError as err:
                    errors = pages.errors(ctx, slot, acc, err.code)
                else:
                    if "saved" in acc:  # a gone ring shows the page once more, never again
                        acc.pop("gone", None)
                    return await self._add_show(after)
        ctx.refused = bool(errors)  # drawn with the type's or the model's refusal
        if (history := getattr(pages, "history", None)) is not None:
            await self._add_read_history(history(ctx, slot, acc))
        fields, suggested = pages.rows(ctx, slot, acc)
        remove, remove_help = self._add_remove_box(ctx)
        fields.update(remove)  # last, after a section too, on every page
        # the type's picture still sees the previous showing
        placeholders = {**pages.placeholders(ctx, slot, acc), **remove_help}
        if recorded:
            acc.setdefault("shown", {})[slot] = {
                "rings": list(rings(ctx, slot, acc)), "watched": deepcopy(dict(watched(ctx, slot, acc)))}
        return self.async_show_form(
            step_id=STEP_OF[slot],
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), nest_suggested(fields, suggested)),
            errors=errors,
            description_placeholders=placeholders,
            last_step=False,
        )

    async def _add_read_history(self, wanted: list[tuple[str, str]]) -> None:
        """Read from the recorder, once per flow, the values each ``(entity, attribute)`` of ``wanted`` took in its
        kept history (``recorder.history.get_significant_states`` with every change, on the recorder's executor; never
        the database file). Every recorded row counts, an attribute-only change included: ``state_changes_during_period``
        keeps only the rows whose state changed, so a preset changed under one hvac mode would be missed. A row is a
        reading only while the entity was readable and reported the attribute: an ``unavailable`` row carries no state
        attribute at all, which is not a reading of ``None``. No recorder, an excluded entity (no rows) or any failure
        is no reading: the page still draws (R18)."""
        if not hasattr(self, "_add_recorded"):
            self._add_recorded: dict[tuple[str, str], frozenset | None] = {}  # per flow
        recorded = self._add_recorded
        for entity_id, attribute in wanted:
            if (entity_id, attribute) in recorded:
                continue
            recorded[(entity_id, attribute)] = None
            if "recorder" not in getattr(self.hass.config, "components", ()):
                continue
            try:
                from homeassistant.components.recorder import get_instance, history
                from homeassistant.util import dt as dt_util

                instance = get_instance(self.hass)
                start = dt_util.utcnow() - timedelta(days=instance.keep_days)

                def values(entity_id: str = entity_id, attribute: str = attribute) -> frozenset:
                    changes = history.get_significant_states(self.hass, start, entity_ids=[entity_id],
                                                             significant_changes_only=False, no_attributes=False)
                    return frozenset(value for state in changes.get(entity_id, ())
                                     if state.state not in ("unknown", "unavailable") and attribute in state.attributes
                                     and isinstance(value := state.attributes[attribute], (str, type(None))))

                recorded[(entity_id, attribute)] = await instance.async_add_executor_job(values)
            except Exception:  # noqa: BLE001  (any failure is no reading, R18)
                recorded[(entity_id, attribute)] = None

    async def _add_gone_page(self, slot: str, acc: dict[str, Any], user_input: dict[str, Any] | None):
        """The page of an accessory whose own entity is gone, drawn by the engine alone: no
        field of the type and no hook of its ``pages``; the picture is the type's page-1 tile named with the saved
        name, then the Remove box. Remove on: removed as on any page. Off: back to the device, nothing changed."""
        if user_input is not None:
            if lift_sections(dict(user_input)).pop(REMOVE, False):
                return await self._add_removed()
            self._add_done_editing(self._add_draft())
            return await self.async_step_add_menu()
        ctx = self.hook_context()
        fields, remove_help = self._add_remove_box(ctx)
        placeholders = {"name": acc["name"], "picture": data_uri(pictures_of(acc["kind"]).tile(ctx, acc["name"])),
                        **remove_help}
        return self.async_show_form(
            step_id=STEP_OF[slot],
            data_schema=self.add_suggested_values_to_schema(vol.Schema(fields), nest_suggested(fields, {})),
            errors={},
            description_placeholders=placeholders,
            last_step=False,
        )

    @staticmethod
    def _add_remove_box(ctx: Context) -> tuple[dict[Any, Any], dict[str, str]]:
        """The engine's own last field on every page of an accessory, and the placeholders it needs: the
        Remove switch in its box, closed, its help the red words, where HA has sections; else the switch unnested."""
        remove = {vol.Optional(REMOVE, default=False): BooleanSelector()}
        box = ctx.section(remove, collapsed=True)
        if box is None:
            return remove, {}
        return {vol.Required(REMOVE_BOX): box}, {REMOVE_HELP: REMOVE_WORDS}

    async def async_step_add_parts(self, user_input: dict[str, Any] | None = None):
        """Page 2 (slot ``parts``)."""
        return await self._add_page("parts", user_input)

    async def async_step_add_values(self, user_input: dict[str, Any] | None = None):
        """Page 3 (slot ``values``)."""
        return await self._add_page("values", user_input)

    # --- the device menu ---

    async def async_step_add_menu(self, user_input: dict[str, Any] | None = None):
        """The device: its pictures, a row per accessory in the device's order (its type, then its Home Assistant
        device's name; a group, "<Type> × N" over its first one's device, at its first one's place: ``_add_rows``), a
        row per suggestion (``_add_suggestions``), "＋ Add switch from device" while it finds anything
        (``_add_switches_found``), add another, Save."""
        draft = self._add_draft()
        if not draft["accessories"]:
            return await (self.async_step_add_more() if draft.get("saved") is not None else self.async_step_add())
        # A full device has no suggestion and no "＋ Add switch from device" row (D19: hidden while it holds 16).
        full = len(draft["accessories"]) >= MAX_ACCESSORIES
        suggestions = [] if full else self._add_suggestions()
        found = None if full else self._add_switches_found()
        switches = bool(found and found[1])  # shown while anything found is not added (D10)
        if switches:
            suggestions = suggestions[:SUGGESTION_SLOTS - 1]
        draft["suggestions"] = suggestions
        placeholders = {
            "device": self._add_device_name(),
            "flash": "".join(f"*{line}*\n\n" for line in self._add_lines()) + (
                f"*{draft['flash']}*\n\n" if draft["flash"] else ""),
            "picture": data_uri(self.device_picture()),
            "types": type_list(),
            # The row's help line: what it found, worded by the finder's type (``parts.found_line``), else none.
            "switches_found": (getattr(get(found[0]).parts, "found_line", lambda items: "")(found[1])
                               if switches else ""),
        }
        texts = self._add_row_texts()
        rows = [row[0] for row in self._add_rows()]
        for index in rows:
            placeholders.update({f"a{index}_type": texts[index][0], f"a{index}_device": texts[index][1]})
        for index, item in enumerate(suggestions):
            placeholders.update({
                f"s{index}_kind": get(item["kind"]).label.lower(),
                f"s{index}_name": item["name"],
                f"s{index}_device": item["device"],
                f"s{index}_entity": item["entity"],
            })
        options = [f"add_a{index}" for index in rows]
        options += [f"add_s{index}" for index in range(len(suggestions))]
        options += ([SWITCHES_STEP] if switches else []) + ([] if full else ["add_more"]) + ["add_save"]
        draft["flash"] = ""
        return self.async_show_menu(step_id=DEVICE_STEP, menu_options=options, description_placeholders=placeholders)

    def _add_lines(self) -> list[str]:
        """The summary's lines on a saved device's accessories, in the device's order:
        its own entity gone; an entity of a part gone; a range the type says needs the device added again in Home
        (``options.readd(saved options, the options it would be stored with)``, asked only of an accessory sent with
        Next: one not sent is stored as it was); and, after the last of a row's other lines, that the row's published
        type changes after Save (``_add_republished``). The words are the engine's; the type only answers."""
        lines = []
        texts = self._add_row_texts()  # a line naming an accessory's row names its group's
        grouped = {index for row in self._add_rows() if len(row) >= 2 for index in row}
        republished = self._add_republished()
        for index, acc in enumerate(self._add_draft()["accessories"]):
            label = get(acc["kind"]).label
            row = " · ".join(texts[index])
            if acc.get("locked"):
                lines.append(f"{label} · {acc['name']}: an entity is disabled or not loaded. Turn it on to change this "
                             "accessory.")
            elif acc.get("withdrawn") and index in grouped:  # its option is gone (D12): as a gone entity, its own words
                lines.append(f"{row}: {acc['name']}'s option is gone. Open it and remove {acc['name']}.")
            elif acc.get("withdrawn"):
                lines.append(f"{label} · {acc['name']}: its option is gone. Remove it.")
            elif acc.get("main_gone") and index in grouped:  # the group's Remove takes all of it: switch this one off
                # a preset switch is a chip on its row's page, not a switch: removed, as a withdrawn one is
                undo = f"remove {acc['name']}" if shares(acc) else f"switch {acc['name']} off"
                lines.append(f"{row}: {acc['name']}'s entity is gone. Open it and {undo}.")
            elif acc.get("main_gone"):
                lines.append(f"{label} · {acc['name']}: its entity is gone. Remove it and add it again.")
            else:
                if acc.get("gone"):
                    lines.append(f"{row}: an entity is gone, open it to pick again.")
                readd = getattr(options_of(acc["kind"]), "readd", None)
                if ("saved" in acc and acc.get("sent") and readd is not None
                        and readd(acc["saved"]["options"], self._add_part_options(acc))):
                    lines.append(f"{row}: its temperature range changed. After Save, "
                                 "remove this device in the Home app and add it again with its code.")
            if index in republished:
                lines.append(republished[index])
        return lines

    def _add_republished(self) -> dict[int, str]:
        """Configure's line for each summary row holding an accessory of the saved device whose published type differs
        between the saved device and the device as Save would store it (``types.published_kinds`` of every stored
        kind, a gone one included), by the position of the row's last accessory, so it follows the row's other lines:
        "<row>: changes to <the new published type> in the Home app after Save. Scenes that use it must be set again."
        ("them" for a row of two or more). The Home app keeps no scene across it. None in a first Add, and none for an
        accessory added in this Configure, which has no scene to lose."""
        draft = self._add_draft()
        if draft.get("saved") is None:
            return {}
        parts = draft["saved"]["options"]["accessories"]
        before = dict(zip((part["id"] for part in parts), published_kinds(part["kind"] for part in parts), strict=True))
        accessories = draft["accessories"]
        now = published_kinds(acc["kind"] for acc in accessories)
        texts = self._add_row_texts()
        lines = {}
        for row in self._add_rows():
            changed = [now[index] for index in row
                       if "saved" in accessories[index] and before.get(accessories[index]["id"], now[index]) != now[index]]
            if changed:
                them = "them" if len(row) >= 2 else "it"
                lines[row[-1]] = (f"{' · '.join(texts[row[0]])}: changes to {get(changed[0]).label} in the Home app "
                                  f"after Save. Scenes that use {them} must be set again.")
        return lines

    def _add_row_device(self, acc: dict[str, Any]) -> str:
        """A row's second line: the Home Assistant device of the accessory's entity, by the name its user gave it, else
        its own; for an entity of no device, the entity's name. One whose own entity is gone: its saved name."""
        if acc.get("main_gone"):
            return acc["name"]
        device = read_entity_device(self.hass, acc["entity"])
        return device_name(device) or self._add_name(acc["entity"])

    def _add_rows(self) -> list[list[int]]:
        """The summary's accessory rows, in the device's order: each the positions of the accessories it reopens."""
        accessories = self._add_draft()["accessories"]
        kinds = [acc["kind"] for acc in accessories]
        return summary_rows(kinds, {kind for kind in kinds if getattr(pages_of(kind), "group", None) is not None})

    def _add_row_texts(self) -> dict[int, tuple[str, str]]:
        """Each accessory's row's two lines, by its position: its type and ``_add_row_device``; for one of a group, the
        group's: "<Type> × N" and the device of its first one whose own entity is still there, else its first one's."""
        accessories = self._add_draft()["accessories"]
        texts = {}
        for row in self._add_rows():
            first = accessories[row[0]]
            label = get(first["kind"]).label
            shown = next((accessories[index] for index in row if not accessories[index].get("main_gone")), first)
            text = (label if len(row) < 2 else f"{label} × {len(row)}", self._add_row_device(shown))
            texts.update({index: text for index in row})
        return texts

    async def _add_row(self, index: int):
        """A row opens a copy of its accessory on its first page; the device keeps its own until Next. A type that
        has ``pages.reopen(ctx, copy)`` opens what that returns (the Outlet lists its device's other outlets, off). A group's row
        opens the one draft its type's ``pages.group(ctx, copies, device name)`` makes of copies of its accessories,
        ``draft["group"]`` their ids and ``editing`` the first one's."""
        draft = self._add_draft()
        if index >= len(draft["accessories"]):
            return await self.async_step_add_menu()
        row = next(row for row in self._add_rows() if index in row)
        if len(row) >= 2:
            held = [deepcopy(draft["accessories"][position]) for position in row]
            acc = pages_of(held[0]["kind"]).group(self.hook_context(), held, self._add_device_name())
            draft.update(current=acc, editing=held[0]["id"], group=[one["id"] for one in held])
        else:
            acc = deepcopy(draft["accessories"][index])
            # one whose own entity is gone has the engine's own page: no hook of its type is called
            if not acc.get("main_gone") and (reopen := getattr(pages_of(acc["kind"]), "reopen", None)) is not None:
                acc = reopen(self.hook_context(), acc)
            draft.update(current=acc, editing=acc["id"])
            draft.pop("group", None)
        return await self._add_show(self._add_first_page(acc))

    async def _add_suggested(self, index: int):
        draft = self._add_draft()
        suggestions = draft.get("suggestions") or []
        if index >= len(suggestions):
            return await self.async_step_add_menu()
        item = suggestions[index]
        try:
            acc = self._add_new(item["kind"], *self._add_sources(item["kind"], [item["entity"]]))
        except ModelError as err:  # the type's ``find_main`` refused it
            draft["flash"] = f"Not added: {err}"
            return await self.async_step_add_menu()
        draft.update(current=acc, editing=None)
        draft.pop("group", None)
        return await self._add_show(self._add_first_page(acc))

    async def async_step_add_switches(self, user_input: dict[str, Any] | None = None):
        """The "＋ Add switch from device" row (Plan D): one new accessory of the finder's type on its first page,
        started on what ``_add_switches_found`` finds now (read again at the tap) and given the draft keys of its
        ``pages.found(ctx, items)``, named with the device's name; with nothing found, the device again."""
        found = self._add_switches_found()
        if not found or not found[1]:
            return await self.async_step_add_menu()
        kind, items = found
        first = items[0]["entity"]
        acc: dict[str, Any] = {"id": uuid4().hex, "kind": kind, "entity": first, "name": self._add_device_name(),
                               "sources": {}, "source_entities": [first], "values": {}, "slots": {}, "options": {}}
        draft = self._add_draft()
        draft.update(current=acc, editing=None)
        draft.pop("group", None)
        acc.update(pages_of(kind).found(self.hook_context(), items))
        return await self._add_show(self._add_first_page(acc))

    async def async_step_add_s0(self, user_input: dict[str, Any] | None = None):
        return await self._add_suggested(0)

    async def async_step_add_s1(self, user_input: dict[str, Any] | None = None):
        return await self._add_suggested(1)

    async def async_step_add_s2(self, user_input: dict[str, Any] | None = None):
        return await self._add_suggested(2)

    async def async_step_add_s3(self, user_input: dict[str, Any] | None = None):
        return await self._add_suggested(3)

    # --- saving ---

    @staticmethod
    def _add_names(accessories: list[dict[str, Any]]) -> list[str]:
        """Each accessory's name as Save stores it, in order: a name already taken gets its type added. An accessory of
        a saved device not sent with Next keeps its saved part's name."""
        names, taken = [], set()
        for acc in accessories:
            if "saved" in acc and not acc.get("sent"):
                name = acc["saved"]["name"]
            else:
                name = acc["name"]
                if name.casefold() in taken:
                    name = fit(f"{name} {get(acc['kind']).label.lower()}", MAX_NAME_LENGTH)
            taken.add(name.casefold())
            names.append(name)
        return names

    def _add_parts(self) -> list[dict[str, Any]]:
        """The draft as the device model's components; names made unique (``_add_names``). An accessory of a saved
        device not sent with Next is its saved part, whole, never encoded again."""
        parts = []
        accessories = self._add_draft()["accessories"]
        for acc, name in zip(accessories, self._add_names(accessories), strict=True):
            if "saved" in acc and not acc.get("sent"):
                parts.append(deepcopy(acc["saved"]))
                continue
            parts.append({"id": acc["id"], "name": name, "kind": acc["kind"],
                          "options": self._add_part_options(acc),
                          "single_service": True, "basic_profile": True})
        return parts

    async def async_step_add_save(self, user_input: dict[str, Any] | None = None):
        """Create the device entry and publish it. A saved device: ``_add_save_saved``."""
        draft = self._add_draft()
        if draft.get("saved") is not None:
            return await self._add_save_saved(draft)
        parts = self._add_parts()
        self._device_name = self._add_device_name()
        self._device_options = {CONF_ACCESSORIES: parts, CONF_PRIMARY: parts[0]["id"]}
        if (refused := await self._add_save_refused(draft)) is not None:
            return refused
        self._draft = None
        return await self._device_save()

    async def _add_save_refused(self, draft: dict[str, Any]):
        """Save's checks on ``self._device_options`` (``validate_device``, each part's model check, the HomeKit
        limits): None when they pass, else the device menu flashed "Not saved: ..."."""
        try:
            for part in validate_device(self._device_options):
                self._assembly_validate(part["kind"], part["name"], part["options"])
            await self._device_validate_limits()
        except Exception as err:
            # The limits check builds each part as setup does, and setup's build wraps a ModelError in Home Assistant's
            # ConfigEntryError, prefixed with the part's name: a refusal either way. Anything else is a bug and stays loud.
            if not isinstance(err, ModelError) and not isinstance(err.__cause__, ModelError):
                raise
            draft["flash"] = f"Not saved: {err}"
            return await self.async_step_add_menu()
        return None

    async def _add_save_saved(self, draft: dict[str, Any]):
        """Save on a saved device: refused while an accessory still has a gone entity; else the
        saved options with ``accessories`` and ``primary`` replaced (every other top-level key kept). Equal to the
        saved options: ``_device_save`` at once, no check. Otherwise Add's checks, then ``_device_save``."""
        texts = self._add_row_texts()
        for index, acc in enumerate(draft["accessories"]):
            if acc.get("locked"):  # stored as it was saved
                continue
            if acc.get("main_gone") or acc.get("gone"):
                what = "an option" if acc.get("withdrawn") else "an entity"
                draft["flash"] = f"Not saved: {' · '.join(texts[index])} still has {what} that is gone."
                return await self.async_step_add_menu()
        saved = draft["saved"]
        parts = self._add_parts()
        self._device_name = self._add_device_name()
        self._device_options = {**deepcopy(saved["options"]), CONF_ACCESSORIES: parts, CONF_PRIMARY: parts[0]["id"]}
        if self._device_options != saved["options"]:
            if (refused := await self._add_save_refused(draft)) is not None:
                return refused
        self._draft = None
        return await self._device_save()

    async def _device_validate_limits(self):
        """Save's HomeKit limits: each part built as setup builds it (from the raw options), then the
        service-count check of ``device_hap.py``."""
        from types import SimpleNamespace

        from .. import _build_model
        from ..device_hap import validate_service_count

        models = [_build_model(self.hass, SimpleNamespace(
            data={CONF_KIND: part["kind"]}, options=part["options"], title=part["name"]))
            for part in self._device_options[CONF_ACCESSORIES]]
        validate_service_count(models)

    async def _device_save(self):
        """Create the ``device`` entry on a free HAP port."""
        from ..config_flow import _async_allocate_port
        try:
            port = await _async_allocate_port(self.hass)
        except ModelError as err:
            return self.async_abort(reason=err.code)
        return self.async_create_entry(title=self._device_name,
                                      data={CONF_KIND: KIND_DEVICE, "port": port, CONF_OUTPUT: OUTPUT_HOMEKIT},
                                      options=deepcopy(self._device_options))


def plural(label: str) -> str:
    """A type's label in the plural, for the flash ("2 Outlets", "2 Switches")."""
    return label + ("es" if label.endswith(("s", "x", "z", "ch", "sh")) else "s")


def summary_rows(kinds: list[str], grouped: set[str]) -> list[list[int]]:
    """The summary's accessory rows, in the device's order, each the positions it reopens: one accessory, or
    every accessory of a kind in ``grouped`` when the device holds two or more of it, as one row at the first one's
    place. Pure."""
    rows: list[list[int]] = []
    groups: dict[str, list[int]] = {}
    for index, kind in enumerate(kinds):
        if kind in groups:
            groups[kind].append(index)
        elif kind in grouped and kinds.count(kind) >= 2:
            groups[kind] = [index]
            rows.append(groups[kind])
        else:
            rows.append([index])
    return rows


def _row_step(index: int):
    async def step(self, user_input: dict[str, Any] | None = None):
        return await self._add_row(index)

    step.__name__ = f"async_step_add_a{index}"
    step.__qualname__ = f"AddSteps.{step.__name__}"
    step.__doc__ = f"The summary's row of accessory {index}: its page, filled."
    return step


for _index in range(ROW_SLOTS):
    setattr(AddSteps, f"async_step_add_a{_index}", _row_step(_index))
del _index
