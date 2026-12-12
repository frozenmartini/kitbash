"""The contract a type fulfils for the Add flow's pages.

Pure: nothing here imports Home Assistant, voluptuous or HAP-python.

A type is a package ``types/<id>/`` whose ``__init__.py`` holds one ``TYPE = DeviceType(...)``. ``TYPE.parts`` is the
type's ``parts.py`` module itself (pure); ``TYPE.pages``, ``TYPE.options`` and ``TYPE.pictures`` are **module paths**
(``f"{__name__}.pages"``) that ``engine/registry.py`` imports lazily, because ``pages.py`` and ``pictures.py`` import
voluptuous and Home Assistant selectors, and importing ``types`` or ``types/<id>`` must need neither.

**Pages are named by slot**, never by step id: ``parts`` (page 2), then ``values`` (page 3). One engine table maps a
slot to its step id; a type never writes one. **Every type draws page 2**: ``slots(draft)`` is never
empty, and a type with nothing to set returns no fields from ``rows``, the engine still drawing the page's picture and
its own last field. The Thermostat draws ``parts`` only (no page 3), and so does the Fan (its ``values`` slot is still declared, reached by no submit).

**The engine's own last field**, ``remove`` (the switch "Remove this accessory"), ends every page of an accessory, after
the type's fields and after a section. A type never sees it: the engine takes it out of a submitted page before
``apply``, and when it is on, removes the accessory without calling a hook of the type.

**A summary row reopens an accessory**: the engine puts a deep copy of the device's accessory on its first page; the
device keeps its own until Next, which replaces it in place (same id, same position). A refused page changes nothing in
the device.

**The draft** is one accessory's dict, today's shape: ``id``, ``kind`` (the type id), ``entity`` (the main pick),
``name``, ``sources`` (part -> entity), ``source_entities``, ``values``, ``slots``, then what the type's
``parts.new_draft`` adds (``options`` always; the Thermostat also ``climate``, ``inventory`` and, after page 2,
``each_mode``). The engine builds the shell (``id``, ``kind``, ``entity``, ``name``, ``sources``, ``source_entities``,
``values``, ``slots``) and merges ``parts.new_draft``'s dict into it. For a type that declares ``pages.rings`` and
``pages.watched``, the engine adds ``shown``: ``{slot: {"rings": [names], "watched": {field: value}}}``, the last drawn
showing of each slot, written after ``pages.placeholders`` (a page's picture still reads the previous showing). No entry
for the slot means this is its first showing; an entry means a later one (after Next showed it again, or a refusal,
or the accessory reopened from its row: the copy keeps every key, ``shown`` included). The engine marks an accessory
in the device ``added`` (True); a type whose page rings from a record of its own (the Thermostat's ``rings``) rings
nothing for a draft so marked.

An accessory of a saved device (Configure) also holds, all the engine's: ``saved``, the stored part
(``id``, ``name``, ``kind``, ``options``, ``single_service``, ``basic_profile``), kept for as long as the accessory lives;
``sent``, True once its page was sent with Next and the engine put it back in place; ``gone``, the type's list of the
parts ``decode`` left empty because their entity is gone, dropped by the engine when it puts the accessory back; and
``main_gone``, True when its own entity is gone (its page is the engine's alone: the type's tile and the Remove box, no
hook of its ``pages`` called), or when an entity its options name is disabled or not loaded, then with ``locked`` True
too (the same page; Save stores it as saved). **An accessory holding ``saved`` and not ``sent`` is stored as it was**: Save writes a
copy of its saved part, whole, and never calls ``options.encode`` for it. One sent is stored as ``encode`` gives it,
with the same id, name and place.

**The device's draft** (the engine's, ``AddSteps.draft``) holds ``accessories`` (in the device's order; the first is
the primary), ``current`` (the accessory on its pages, None otherwise), ``flash``, ``suggestions``, ``editing`` (the id
of the accessory whose copy is on its pages, None for a new one) and ``named`` (True when page 1's Name was typed for
the first accessory: it stays the device's name when the primary is removed), and, once a type's ``accessories`` hook
(below) has added a group of two or more as the first of an Add draft, ``title``: the page's name, the device's name from
then on (a typed name then moves to no accessory when the primary is removed), and, while a group's summary row is
reopened (the ``group`` hook below), ``group``: the ids of the accessories on the pages, ``editing`` the first one's. In
Configure it also holds ``saved``,
``{"title": the entry's title, "options": a deep copy of the entry's options}`` (``AddSteps.load_saved``): the device's
name is then the title, nothing renames an accessory, nothing left opens page 1 without Name, and Save keeps every
other top-level key of the saved options. A draft without ``saved`` (read with ``.get``) is the Add flow's.

**A saved part turned back** (Configure; ``AddSteps.decoded(part)``). Each type's ``options.decode`` is
the inverse of its ``options.encode``: the accessory's draft is **the device read as it is today, as page 1 reads it
(``parts.new_draft``), then every saved pick put over it.** A part stored off is off; nothing a prefill finds today
replaces a saved pick, fills a saved empty one or turns on a part saved off. The engine gives the shell (the part's
``id`` and ``name``, ``kind``, ``entity`` = ``main(options)``, ``sources`` and ``values`` and ``slots`` empty,
``source_entities`` = ``[main]``), the type's keys over it (a type's ``new_draft`` may set ``name``: the saved name
wins), ``added`` True and ``saved``, a deep copy of the part; for a type that declares ``rings`` and ``watched``, a
``shown`` record of a showing with no ring for each of its slots, so the page opens as a later showing and Next with
nothing changed goes straight on. ``decode`` is handed a copy of the options and never writes into them.

- **The round trip**: for every shape today's pages store, with every entity present, ``encode(decode(options))``
  equals the options, key for key and value for value.
- **The refusal**: ``decode`` raises ``ModelError("device_no_configure", ...)`` for a key or a value its ``encode``
  never writes, or a key ``encode`` always writes that is missing; it does not guess at an older shape. A key in the
  type's optional ``options.IGNORED_KEYS`` is the one exception: tolerated whatever it holds, and left out of the
  round trip. The engine
  gives the same code for a kind no type registers, a part not stored with ``single_service`` and ``basic_profile``
  both true, and any ``ModelError`` of ``main``, ``decode`` or ``parts.new_draft``.
- **``sources``** is what a page 1 pick of the own entity would bring: the entity, then its device's entities (child
  devices too, each once), the type's ``MainPart.own_domain`` ones left out. A type that stores its own list of source
  entities returns ``source_entities`` from ``decode`` as stored; every other type
  leaves the engine's ``[main]``, and the page offers what the device has today.
- **Gone** (``Context.gone(entity_id)``: Home Assistant has neither a state nor an entity-registry entry for it; an
  ``unavailable`` or disabled entity is not gone, and an empty id is not). A saved part of the accessory whose entity is
  gone opens on its page with its switch on and its picker empty, and ``decode`` lists it by name in the draft's
  ``gone``; the type's page rings a part listed there, on a later showing, while its switch is on and its picker is
  still empty, the way it rings an empty part. The accessory's own entity gone: the engine returns the shell with
  ``main_gone`` True and calls nothing else of the type, ``decode`` included. So it does, with ``locked`` True as well,
  when an entity the options name (``source_entities`` and ``IGNORED_KEYS`` aside) has a registry entry and no state:
  disabled or not loaded, so today's device cannot be read through it.

**The hooks** are plain functions taking the engine context (``ctx``, below) first:

| Module | Hook | Returns |
|---|---|---|
| ``parts`` | ``MAIN`` | a ``MainPart``: the page-1 pick (role, domains, device filter, fallback, pick-among, noun) |
| ``parts`` | ``find_main(ctx, entity_ids, picked)`` | optional: the main in the type's own order (``picked``: the one entity picked, None for a device); None leaves it to the engine's matching; a ``ModelError`` refuses the pick on page 1 with its code |
| ``parts`` | ``power_among(ctx, entity_ids)`` | optional: for a device picked on page 1 (``entity_ids``: its entities), the entities page 1's "Power switch" dropdown offers, or ``[]`` for none. The engine leaves out what the device being built uses, sorts them by name and draws the dropdown under Choose device, empty, in place of going on (never with ``pick_among``'s dropdown: that one wins); Next with it empty is refused on it (``add_pick_power``), and a pick goes on as if picked in Choose entity. The Thermostat: the device's switches when it has no climate, no mode select and none found as its power |
| ``parts`` | ``suggest_switches(ctx, device_ids, lookups, held)`` | optional, one type: what the device menu's "＋ Add switch from device" row offers (Plan D), page-2 items (``{"entity"}``, or ``{"entity", "option"}`` for a preset). The engine gives the devices of the accessories so far, ``lookups`` (each accessory whose own entity is not gone: every entity it names and its device, for a scene or script lookup) and ``held`` (every accessory with every entity it names; the Switch also finds the presets of every climate and fan named there, with or without a device). The row shows, in the last suggestion slot, while this finds anything; a tap opens one accessory of this type on its first page with the draft keys ``pages.found`` gives (the Switch) |
| ``parts`` | ``ADD_DOMAINS`` | ``{part: domains}``: what each part's picker offers on the Add flow's pages |
| ``parts`` | ``part_filter(part)`` | the picker's ``filter`` as plain dicts; ``pages`` wraps each in ``EntityFilterSelectorConfig`` |
| ``parts`` | ``can_fill(ctx, part, entity_id)`` | whether the entity can fill the part (``ctx.candidates`` asks it) |
| ``parts`` | ``new_draft(ctx, entity_id, sources)`` | the type's keys of a new draft (merged into the engine's shell) |
| ``pages`` | ``PAGES`` | every slot the type can draw, in order (the step shells' guard) |
| ``pages`` | ``slots(draft)`` | the slots this draft draws, in order; never empty |
| ``pages`` | ``next(page, draft)`` | the slot after ``page``, or ``"menu"`` (the engine then adds the accessory) |
| ``pages`` | ``apply(ctx, page, draft, user_input)`` | stores the submitted form in the draft; returns the type's own errors |
| ``pages`` | ``validate(ctx, page, draft)`` | the type's own checks on the stored draft (``apply`` returns them) |
| ``pages`` | ``errors(ctx, page, draft, code)`` | a model refusal's code on the field it lands on, else ``{"base": code}`` |
| ``pages`` | ``rows(ctx, page, draft)`` | ``(fields, suggested)``, ready for ``add_suggested_values_to_schema``; the engine adds ``remove`` after them |
| ``pages`` | ``placeholders(ctx, page, draft)`` | the page's ``description_placeholders`` (``name``, ``picture``) |
| ``pages`` | ``rings(ctx, page, draft)`` | optional, with ``watched``: what this showing rings, names; any ring shows the page again on its Next (the engine asks only whether any) |
| ``pages`` | ``watched(ctx, page, draft)`` | optional, with ``rings``: a plain dict, read from the draft, of the fields whose change shows the page again (switches, entity pickers) |
| ``pages`` | ``accessories(ctx, draft)`` | optional: the accessory drafts this draft becomes when added, in order, each a full single accessory (the shell's keys with its own ``id``, ``entity``, ``name``, and the type's keys). Without it, the draft itself is added. With it, each is model-checked; one carrying the id of an accessory of the device not on the pages is put back in its place; a new draft's others are all appended ("<Type> added." for one, "N <Type>s added." for more); a reopened one's: the one carrying the reopened id replaces it in place, the others are appended, and when none carries it, it leaves its place as Remove takes one out |
| ``pages`` | ``group(ctx, held, name)`` | optional: a type that has it has its accessories, two or more in one device, drawn as one summary row at the first one's place ("<Type> × N", the first one's device); the row opens the one draft this returns, given copies of them in the device's order (``held``) and the device's name. Its Next goes through ``accessories``: each one carrying the id of one of ``held`` is put back at that one's place, the others of ``held`` leave, the rest are appended, no flash; its Remove takes every one of ``held`` out ("N <Type>s removed.") |
| ``pages`` | ``found(ctx, items)`` | with ``parts.suggest_switches``: the draft keys of the "＋ Add switch from device" page, given what the finder found, none cut (the page bounds what it draws) |
| ``pages`` | ``history(ctx, page, draft)`` | optional: ``(entity, attribute)`` pairs whose recorded history the engine reads from the recorder before each showing of a page (each once per flow); the hooks then see the values the attribute took as ``ctx.recorded(entity, attribute)``, ``None`` when there is no reading (no recorder, a failure). The Switch: a climate's ``preset_mode`` (R18) |
| ``pages`` | ``reopen(ctx, acc)`` | optional: the draft a lone accessory's summary row opens, given a copy of it (``engine/flow.py`` ``_add_row``); without it the copy itself. Not called for one whose own entity is gone (``main_gone``: the engine's own page). The Outlet and the Switch list the device's other outlets or switches there, off |
| ``options`` | ``encode(ctx, draft)`` | the part's stored ``options`` (the engine's ``_add_part_options``) |
| ``options`` | ``main(options)`` | the accessory's own entity, read from its stored options (pure) |
| ``options`` | ``decode(ctx, options, sources)`` | the type's draft keys for one saved part, or a ``ModelError`` ``device_no_configure`` (below); ``sources`` is the list ``parts.new_draft`` gets today: the own entity, then its device's entities. Keys ``main_gone`` and ``withdrawn`` mark one its entity no longer offers (a preset switch's option, D12): the engine draws it as gone, in its own words |
| ``options`` | ``readd(saved, new)`` | optional: whether storing the options ``new`` over ``saved`` needs the device added again in Home |
| ``options`` | ``IGNORED_KEYS`` | optional: the stored keys an older entry may hold that the type tolerates and never reads; ``decode`` neither refuses nor compares them, and no entity in them locks the accessory (the Thermostat: ``setpoint_more``) |
| ``pictures`` | ``tile(ctx, name)`` | page 1's tile for the type, an SVG string |
| ``pictures`` | ``device_state(ctx, draft)`` | the accessory as the device picture draws it (a ``Control`` or a ``Thermostat``) |
| ``pictures`` | ``status(state)`` | its status words ("On", "40%", "Heat to 21°") |
| ``pictures`` | ``device_tile(name, draft, state, status)`` | the device's tile when this accessory is the primary; ``status`` is the count line when the device holds several |
| ``pictures`` | ``device_tile_in(name, draft, state, status, kinds)`` | optional: the device's tile when this accessory is the primary of a device of several, given the kinds as the device publishes them (``types.published_kinds``), in order; asked in place of ``device_tile`` there (the Outlet: the power strip from three Outlets; the Fan and the Light: the ceiling-fan icon when the device holds both) |
| ``pictures`` | ``LEADS_LINE`` | optional, True: as the primary of a device of several, its opened view's line is the readings (``line_part``) in place of the count, when another accessory than the primary gives a reading too; with none the line is the count |
| ``pictures`` | ``line_part(state)`` | optional: its words on that line ("Current 78°", "Speed 60%"), or None |
| ``pictures`` | ``published_name(name)`` | optional: the name it publishes, which the device picture's strip sorts by; without it, the name stripped (the Fan: ``cleanup_name``) |
| ``pictures`` | ``on(state)`` | whether the state it drew is on (the count line: "All On", "All Off", "N On") |
| ``pictures`` | ``control(state)`` | the tall ``Control`` it adds to the strip of a device of several, or None: it gives ``block``. A ``Control``'s ``dots`` are drawn only in the accessory's own ``opened`` view, never in the strip; its ``direction`` button is drawn under its slider in the strip |
| ``pictures`` | ``block(draft, state)`` | its own ``tiles.Block`` (drawing and height) in the strip, for a type whose ``control`` is None |
| ``pictures`` | ``strip(draft, state, kinds)`` | optional: its cell in the strip (a ``Control`` or a ``tiles.Block``), given the kinds of the accessories drawn as the device publishes them (``types.published_kinds``: a Switch among Switches and Outlets alone is an Outlet), in order (``kinds[0]`` is the primary's, or, when Configure leaves out a primary whose entity is gone, the first drawn's); a type that has it is not asked ``control`` or ``block`` (the Outlet: a round button only when an Outlet is primary, its name only beside another Outlet) |
| ``pictures`` | ``opened(name, draft, state, status)`` | the opened view when it is the device's only accessory |
| ``pictures`` | ``row(state)`` | the cells of its small-tile row after ``TYPE.icon``, the accessory's own name (the grouped tile of Outlets: ``TYPE.label`` × N) and its status |

The engine runs a submitted page as: ``remove`` taken out (on: the accessory removed, nothing below run); then
``errors = pages.apply(...)``; if none, where it goes: the same slot again when the
type declares ``rings`` and ``watched`` and the showing just submitted had a ring or a watched pick changed (``pages.next``
is then not asked), else ``pages.next(...)``; then the model check (``_assembly_validate`` on ``options.encode``, inside
``_add_accessory`` for ``"menu"``), a ``ModelError`` becoming ``pages.errors(...)`` on the page drawn again; if none, the
slot is shown, or ``"menu"`` adds the accessory (or, reopened from its row, puts it back in place). ``pages.errors`` is total for the type's pages: it answers every code,
``{"base": code}`` where today's ``ERROR_FIELD`` lookup lands nowhere on the page, so the engine needs no fallback for
these pages.

``pages.next`` shadows the builtin inside a ``pages.py``: such a module calls ``builtins.next`` for the builtin.

**Randomness stays at the caller of today's code.** A picture function calls ``random.choice`` itself, at the line
today's code does, through the ``random`` module (``patch.object(random, "choice", ...)`` must reach it).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


@dataclass(frozen=True)
class MainPart:
    """What page 1 may pick as the accessory's own entity (today ``MAIN_PART``, ``MAIN_DOMAINS``, the Thermostat's
    device filter, its fallback and its Climate dropdown).

    - ``role``: the builder's matching role the main entity fills (``suggest_parts(...)[role]``).
    - ``domains``: a picked entity of these domains is the main as it is; ``domains[0]`` is the domain the device
      picker filters by (unless ``device_filter`` says more), the domain a tie is broken in ("the first unused"), and
      the domain Kitbash's grey device picker lists.
    - ``device_filter``: the device picker's ``entity`` filter as plain data: one dict, or a list of dicts (each
      becomes one ``EntityFilterSelectorConfig``); ``None`` means ``{"domain": domains[0]}``.
    - ``own_domain``: entities of this domain among the sources are accessories of their own and are left out of
      ``source_entities`` (a fan's other fans, a thermostat's other climates); ``None`` keeps them all.
    - ``fallback``: when no entity of ``domains`` is the main, the role whose match is the main instead (the
      Thermostat's mode select; a number is never one); ``parts.fallback_like(ctx, entity_id)`` then picks one
      when the role matched none. ``None``: no fallback, the pick finds nothing.
    - ``pick_among``: a device picked with two or more unused entities of ``domains[0]`` draws page 1's dropdown of
      them (today's Climate dropdown; only the Thermostat turns it on). Page 1's other dropdown, "Power switch", is
      not a field here: the optional ``parts.power_among`` hook gives its choices (the hooks table), and it is drawn
      only when this one is not.
    - ``noun``: the type's word in the "none found" error (the code ``add_no_type``, one for every type).
    - ``suggest_domains``: the entity domains the device menu suggests as more of this type, found on the same Home
      Assistant devices as the accessories so far (the Fan's ``fan``, the Light's ``light``); the Thermostat, the
      Outlet and the Switch give none (the Switch's are on its "＋ Add switch from device" page), so a climate is never
      suggested.
    """

    role: str
    domains: tuple[str, ...]
    noun: str
    device_filter: Any = None
    own_domain: str | None = None
    fallback: str | None = None
    pick_among: bool = False
    suggest_domains: tuple[str, ...] = ()


@dataclass(frozen=True)
class DeviceType:
    """One type, as the engine's registry lists it.

    ``homekit`` is the type's existing ``DECLARATION``; ``parts`` its ``parts.py`` module; ``pages``, ``options`` and
    ``pictures`` dotted module paths, imported lazily by ``engine/registry.py``; ``ha`` the HA-side declaration
    (later; ``None`` today)."""

    id: str
    label: str
    icon: str
    parts: Any
    homekit: Any
    pages: str
    options: str
    pictures: str
    ha: Any = None
    # The dotted path of the type's runtime module, whose ``build(hass, name, options)`` does the Home Assistant reads
    # and returns the part's model. ``None`` means the convention
    # ``<package>.types.<id>.setup``, i.e. ``setup`` beside ``parts``, which ``engine/registry.py`` resolves.
    setup: str | None = None


class Context(Protocol):
    """What a hook may ask the engine. Nothing here depends on a type, and nothing is a flow step.

    Reads: ``hass``; ``states`` (``hass.states``); ``attrs(entity_id)`` (a copy of the state's attributes, ``{}``
    without a state); ``name(entity_id)`` (its friendly name fitted to the name length); ``device_of(entity_id)`` (its
    device entry or None; ``engine.inventory.read_entity_device``); ``read(entity_id)`` (``engine.inventory.
    read_device`` of its device, or None when it has no device); ``picked`` (the one entity picked on page 1 for the
    accessory being started, None when a device was picked); ``gone(entity_id)`` (Home Assistant has
    neither a state nor an entity-registry entry for it; ``unavailable`` and disabled are not gone); ``used()``
    (the entity ids of the device's accessories other than the one on its pages, a reopened copy's own matched by id, a
    reopened group's all of them; a preset switch's source left out); ``held()`` (copies of those accessories);
    ``recorded(entity_id, attribute)`` (the values the attribute took in the recorder's kept history, read for
    ``pages.history`` before the page was drawn; ``None`` when not read); ``refused`` (True while the engine draws a page it refused, by the type's ``apply``
    or the model check; a page's ``placeholders`` reads it).

    The look of ``engine/pages.py``, by name: ``modern`` (True where HA can hide fields, i.e. ``VisibleOptional``
    is not None, read when asked so a patched module is met), ``visible_marker``, ``source_field``, ``slot_field``,
    ``value_field``, ``num``, ``shown``, ``line``, ``default``, ``box``, ``Divider``, ``section(fields, collapsed)``
    (a collapsible section, or None on an HA without sections: the page then draws its fields unnested; a "shown
    while" condition cannot cross a section's border), and ``candidates(draft, part)``
    (the engine's ``_add_candidates``: the entities page 2 prepares a line for, over ``parts.ADD_DOMAINS`` and
    ``parts.can_fill`` of the draft's type).

    The setup-time reads (``fan_info``, ``number_info``, ``select_info``, ``mode_options``, ``mqtt_speed_range``,
    ``_friendly_name``) are not wrapped: a hook imports them from ``sources`` inside the function and
    passes ``ctx.hass``.
    """

    hass: Any
    states: Any
    modern: bool
    picked: str | None
    refused: bool

    def attrs(self, entity_id: str) -> dict[str, Any]: ...

    def name(self, entity_id: str) -> str: ...

    def device_of(self, entity_id: str | None) -> Any: ...

    def read(self, entity_id: str | None) -> Any: ...

    def candidates(self, draft: dict[str, Any], part: str) -> list[str]: ...

    def gone(self, entity_id: str | None) -> bool: ...

    def used(self) -> list[str]: ...

    def held(self) -> list[dict[str, Any]]: ...


def switched_on(draft: dict[str, Any]) -> list[str]:
    """The draft's switches that are on, in order."""
    return [key for key, on in draft["options"].items() if on]
