"""The Outlet type's Add-flow pages (owner, 2026-11-15): page 2 (slot ``parts``) and page 3
(slot ``values``); one Outlet accessory per outlet going in.

- **Page 2**, the same for a device pick and an entity pick: the picture; one on/off switch per outlet found
  (``draft["outlets"]``, by name, labelled with the entity's name, all on to start); "More outlets", a several-entity
  picker of ``parts.DOMAINS`` (switches, input_booleans and the momentary four), offering nothing already found or already in the device; then the engine's
  Remove box. For a new Outlet, nothing on and nothing picked is refused ("Turn on or pick at least one outlet."); for a
  row reopened from the summary it is not: those accessories are removed, as the Remove box takes them (owner,
  2026-11-16). A device that would hold more than ``MAX_ACCESSORIES`` is refused, on "More outlets"; the count is the
  device's accessories (``ctx.held()``), not its entities (third read 7).
- **Page 3**: the picture (the outlets going in, by name), the line "Home app sorts outlets by name.", then one Name box
  per outlet going in, sorted by the entity's name and labelled with it. Two or more outlets: each box prefilled with
  its entity's name; one: with the page's name. A box left empty takes the entity's name back. Configure keeps no
  rename: a saved Outlet has no box, so page 3 is drawn only for outlets newly added, and with none Next on page 2 goes
  back to the summary.
- **Next on page 3** (or page 2 with no box): the engine adds what ``accessories`` gives: one Outlet per outlet going
  in, sorted by its name; the main keeps the draft's id, so a reopened Outlet is put back in place and what it picked
  is appended.
- **A strip**: a device holding two or more Outlets has one summary row for
  them, which reopens page 2 on the draft ``group`` gives: a switch per Outlet of the strip, on, and one per other outlet
  found on the device of each of them (``listed``), off, all by name, then "More outlets"; a lone Outlet's row opens the
  same through ``reopen``. Each Outlet left on comes back from ``accessories`` as it was in the device (its id, its name, its
  saved state), so the engine puts it back in place; one switched off is left out, so it leaves; one picked is new.
  Page 3 has a box for each outlet going in that is not saved, an Outlet of the strip prefilled with its current name;
  in Configure a saved Outlet has none.

**Preset switches** (the Switch's, Plan D, ``types/switch/presets.py``): an item of page 2 is ``{"entity", "on"}``, a
preset's also ``"option"``, one item per option, and every item is keyed by ``presets.key`` (the entity, or
``entity|option``; second read 1), as are ``names`` and ``members``. Page 2 draws each source first (R6, R7: the
climates, then the fans, then the dropdowns), then the plain switches by name: per source a multi-pick dropdown
(``on_<k>``; each chip is one switch, R1, R2) labelled with the source's name, which the frontend draws bold, its help
line "Add a switch for each of these presets" under the chips (owner, 2026-12-09, layout A: no heading line), then its
"When a switch turns off, change to" pick (``off_<k>``) when it has one (``presets.has_pick``),
always drawn, empty unless the device already holds a switch of that source (never prefilled with a value it no longer
offers, N3), required on submit only while one of its switches is on; Next writes the pick into every switch of that
source, those already in the device too (third read 12). The pick offers "Back to regular …" by ``presets.regular``,
a climate's recorded history read by the flow first (``history``, R18). Presets are drawn Off (D13). The device menu's
"＋ Add switch from device" row opens a draft marked ``found`` (``types/switch/pages.py`` ``found``): all off, each
multi-pick listing the options not yet in the device and no chip (G2), no "More switches". A reopened row's multi-pick
lists the source's whole list with the device's switches of it as chips, and any it holds that the source no longer
lists, labelled with its saved name (R11, G1, B5): a chip removed takes that switch out, a chip added adds one.

Field keys go by position, 16 of each (``outlet_<n>`` numbered over the plain switches only, ``name_<n>``, and per
source ``on_<k>``, ``off_<k>``): at most 16 sources and 16 plain switches are drawn, the rest wait for the
next opening (B1). Their labels are placeholders (``<field>_label``) filled with the entity's name (the multi-pick's,
the source's name; "When a switch turns off, change to"); the multi-pick's help line is the placeholder ``on_<k>_help`` (``ON_WORDS``).

**Shared with the Switch**: the hooks below take ``words``, what the page
names the type by (``Words``: "More outlets" field, page 3's line, the refusal, the lone picture's icon, the finder's
test); ``OUTLET`` unless given, so the Outlet's pages are as they were.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

import voluptuous as vol
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from ...const import MAX_ACCESSORIES, MAX_NAME_LENGTH
from ...model import cleanup_name
from ...tiles import ICON_OUTLET, data_uri, fit, name_key
from ..switch.presets import (
    CLIMATE,
    DROPDOWNS,
    FAN,
    MODE,
    NONE,
    automatic_off,
    choices,
    domain,
    has_pick,
    is_preset,
    item_key,
    key,
    label,
    pick_label,
    pick_values,
    picked,
    reads_no_preset,
    regular,
    stored,
    switchable,
)
from .parts import DOMAINS, by_name, is_outlet, others_on_device
from .pictures import accessory, is_momentary, strip_picture

PAGES: tuple[str, ...] = ("parts", "values")
# Page 2's "More outlets" and page 3's line (the owner's words).
MORE = "more"
LINE = "names_line"
LINE_WORDS = "Home app sorts outlets by name."
# The Off pick's label (owner, 2026-12-09, R2; was "Off sends", then "When turned off, change to").
OFF_WORDS = "When a switch turns off, change to"
# The multi-pick's help line, under its chips (R2; owner's layout A, 2026-12-09: the label is the source's name).
ON_WORDS = "Add a switch for each of these presets"
# The attribute a climate's recorded history is read for (R18).
PRESET_ATTRIBUTE = "preset_mode"
# A page draws at most as many switches and boxes as a device holds accessories.
SLOTS = MAX_ACCESSORIES
# What a draft carries for its pages only, never into an accessory.
PAGE_ONLY = ("boxes", "offs", "found")


@dataclass(frozen=True)
class Words:
    """What the pages name their type by, where it says outlet: the "More outlets" field (its label is
    ``strings.json``'s), page 3's line field and its words, the refusal of nothing on, the icon of the one outlet's
    picture, and ``fits``, the test of a switch found on a device (``parts.outlets_of``)."""

    more: str = MORE
    line: str = LINE
    line_words: str = LINE_WORDS
    none: str = "add_pick_outlet"
    icon: str = ICON_OUTLET
    fits: Any = is_outlet


OUTLET = Words()


def switch_field(index: int) -> str:
    return f"outlet_{index}"


def name_field(index: int) -> str:
    return f"name_{index}"


def off_field(index: int) -> str:
    return f"off_{index}"


def on_field(index: int) -> str:
    return f"on_{index}"


def label_key(field: str) -> str:
    """The placeholder holding a switch's or a box's label: the entity's name."""
    return f"{field}_label"


# --- what goes in ---


def own_key(draft: dict[str, Any]) -> str:
    """The draft's own item's key: its entity, with its option for a preset switch."""
    return key(draft["entity"], draft.get("option"))


def members(draft: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """A reopened strip's Outlets by key, as the device held them (``group``); none for any other draft."""
    return {key(member["entity"], member.get("option")): member for member in draft.get("members") or ()}


def item_of(draft: dict[str, Any], one: str) -> dict[str, Any]:
    """The page-2 item of a key: a found one's, else one picked in "More outlets" (a plain entity). (The module's
    ``next`` is the contract's hook, so no builtin ``next`` here.)"""
    for item in draft["outlets"]:
        if item_key(item) == one:
            return item
    return {"entity": one}


def shown_name(ctx: Any, draft: dict[str, Any], item: dict[str, Any]) -> str:
    """An item's label on page 2: its entity's name (a preset's: the option as Home Assistant shows it); an Outlet of a
    reopened strip whose entity is gone or locked, which has no name of its own to read, its saved name."""
    member = members(draft).get(item_key(item))
    if member is not None and (member.get("main_gone") or member.get("locked")):
        return member["name"]
    if is_preset(item):
        return label(ctx, item["entity"], item["option"])
    return ctx.name(item["entity"])


def own_name(ctx: Any, draft: dict[str, Any], one: str) -> str:
    """An item's own name for a Name box: its entity's name; a preset's, the option's label made a HomeKit name, else
    the option (second read 16)."""
    item = item_of(draft, one)
    if is_preset(item):
        return fit(cleanup_name(label(ctx, item["entity"], item["option"]), fallback=item["option"]), MAX_NAME_LENGTH)
    return ctx.name(item["entity"])


def going_in(draft: dict[str, Any]) -> list[str]:
    """The keys of the items switched on, then the entities picked in "More outlets", each once."""
    return list(dict.fromkeys([item_key(outlet) for outlet in draft["outlets"] if outlet["on"]] + list(draft["more"])))


def unnamed(draft: dict[str, Any]) -> list[str]:
    """The outlets going in that get a Name box: all of them, but a saved Outlet's own (Configure keeps no rename), and
    for a reopened strip every one of its Outlets that is saved."""
    own = own_key(draft) if "saved" in draft else None
    held = members(draft)
    return [one for one in going_in(draft) if one != own and "saved" not in held.get(one, {})]


def boxes(ctx: Any, draft: dict[str, Any]) -> list[str]:
    """Page 3's boxes: the outlets that get one, sorted by their names."""
    return sorted(unnamed(draft), key=lambda one: name_key(own_name(ctx, draft, one)))[:SLOTS]


def prefill(ctx: Any, draft: dict[str, Any], one: str) -> str:
    """An outlet's name before page 3 is sent: a name given it on page 3; else, of two or more going in, its entity's
    name; of one, the page's name. An Outlet already in the device (reopened from its row, or saved) has its own name
    for its own entity: the accessory's ``name``, which a removal may have moved a page-1 name onto;
    so has each Outlet of a reopened strip. The "＋ Add switch from device" page's items always take their own names:
    its page's name is the device's."""
    if one in draft["names"]:
        return draft["names"][one]
    if (member := members(draft).get(one)) is not None:
        return member["name"]
    if draft.get("added") and one == own_key(draft):
        return draft["name"]
    return own_name(ctx, draft, one) if len(going_in(draft)) > 1 or draft.get("found") else draft["name"]


# --- the sources of preset items ---


def sources(draft: dict[str, Any]) -> list[str]:
    """The entities whose options are items of page 2, in the order drawn (each once), at most ``SLOTS`` (B1)."""
    return list(dict.fromkeys(item["entity"] for item in draft["outlets"] if is_preset(item)))[:SLOTS]


def plains(draft: dict[str, Any]) -> list[dict[str, Any]]:
    """The plain switches drawn, numbered over themselves only, at most ``SLOTS`` (B1)."""
    return [item for item in draft["outlets"] if not is_preset(item)][:SLOTS]


def of_source(draft: dict[str, Any], entity: str) -> list[dict[str, Any]]:
    """The preset items of one source, in the draft's order."""
    return [item for item in draft["outlets"] if is_preset(item) and item["entity"] == entity]


def chip_values(ctx: Any, draft: dict[str, Any], entity: str) -> list[str]:
    """A source's multi-pick options: on the found page its items (the options not yet in the device, G2); on a
    reopened row the source's whole list of switches (R11, G1), then each item it no longer lists (B5)."""
    mine = [item["option"] for item in of_source(draft, entity)]
    if draft.get("found"):
        return mine
    listed = switchable(entity, ctx.attrs(entity))
    return [*listed, *(option for option in mine if option not in listed)]


def chip_label(ctx: Any, draft: dict[str, Any], entity: str, option: str) -> str:
    """A chip's label: an item's as page 2 names it (a gone one: its saved name, B5); else the option as HA shows it."""
    for item in of_source(draft, entity):  # (the module's ``next`` is the contract's hook)
        if item["option"] == option:
            return shown_name(ctx, draft, item)
    return label(ctx, entity, option)


def listed_of(ctx: Any, entity: str) -> list[str]:
    """A source's whole list, as it reports it now."""
    return choices(entity, ctx.attrs(entity))


def off_of(ctx: Any, draft: dict[str, Any], item: dict[str, Any]) -> Any:
    """What a preset item going in stores as its Off: a dropdown of two, the other option; else the page's pick for its
    source (``draft["offs"]``); else what it held."""
    entity = item["entity"]
    if (auto := automatic_off(entity, listed_of(ctx, entity), item["option"])) is not None:
        return auto
    value = (draft.get("offs") or {}).get(entity)
    if value:
        return stored(value)
    member = members(draft).get(item_key(item))
    return deepcopy(member.get("off")) if member is not None else deepcopy(draft.get("off"))


def seed_offs(ctx: Any, draft: dict[str, Any]) -> None:
    """Each source's Off pick as the device holds it (third read 12): the Off of a switch of that source already on
    the page (a member, the draft's own) or in the device (``ctx.held()``), else none; a source of two options has no
    pick."""
    held = [*(draft.get("members") or ()), *([draft] if is_preset(draft) else []), *ctx.held()]
    offs: dict[str, str | None] = {}
    for entity in sources(draft):
        if not has_pick(entity, listed_of(ctx, entity)):
            continue
        offs[entity] = None
        for one in held:
            if one.get("entity") == entity and is_preset(one) and (value := picked(one.get("off"))) is not None:
                offs[entity] = value
                break
    draft["offs"] = offs


def picks(ctx: Any, draft: dict[str, Any]) -> list[tuple[int, str]]:
    """The Off picks drawn: ``(k, entity)`` for each source with one, ``k`` its source's position."""
    return [(index, entity) for index, entity in enumerate(sources(draft)) if has_pick(entity, listed_of(ctx, entity))]


def history(ctx: Any, page: str, draft: dict[str, Any]) -> list[tuple[str, str]]:
    """The recorded histories the flow reads before page 2 is drawn (R18), ``(entity, attribute)``: each climate
    source that lists no ``none`` and does not read no preset now (``reads_no_preset``: a preset, or no reading at
    all), whose "Back to regular mode" then rests on its history."""
    if page != "parts":
        return []
    wanted = []
    for entity in sources(draft):
        attrs = ctx.attrs(entity)
        if domain(entity) == CLIMATE and NONE not in choices(entity, attrs) and not reads_no_preset(attrs):
            wanted.append((entity, PRESET_ATTRIBUTE))
    return wanted


# --- routing ---


def slots(draft: dict[str, Any]) -> tuple[str, ...]:
    """Page 2, then page 3 when an outlet going in gets a Name box."""
    return ("parts", "values") if unnamed(draft) else ("parts",)


def next(page: str | None, draft: dict[str, Any]) -> str:  # noqa: A001 (the contract's name)
    """Page 3 after page 2 when it has a box, else the device."""
    return "values" if page == "parts" and unnamed(draft) else "menu"


# --- a submitted page ---


def validate(ctx: Any, page: str, draft: dict[str, Any], words: Words = OUTLET) -> dict[str, str]:
    """Page 2: one outlet at least; no more than ``MAX_ACCESSORIES`` in the device after adding. A row reopened from the
    summary (a lone Outlet's, ``added``; a strip's, ``members``) with nothing going in is no refusal: its accessories
    leave the device (the engine's ``accessories`` gives none, and it removes them as the Remove box does; owner,
    2026-11-16). A source with a switch on and its Off pick empty is refused on that pick. The "＋ Add switch from
    device" page has no "More switches": its refusals are at the top."""
    if page != "parts":
        return {}
    going = going_in(draft)
    if not going:
        return {} if draft.get("added") or "members" in draft else {"base": words.none}
    # A switch of the device whose entity or option is gone, or locked, is kept as it is: it needs no pick.
    held = members(draft)
    on = {item["entity"] for item in draft["outlets"]
          if item["on"] and is_preset(item) and not held.get(item_key(item), {}).get("main_gone")}
    missing = {off_field(index): "add_pick_off" for index, entity in picks(ctx, draft)
               if entity in on and not (draft.get("offs") or {}).get(entity)}
    if missing:
        return missing
    if len(ctx.held()) + len(going) > MAX_ACCESSORIES:
        return {"base" if draft.get("found") else words.more: "too_many_accessories"}
    return {}


def apply(ctx: Any, page: str, draft: dict[str, Any], user_input: dict[str, Any],
          words: Words = OUTLET) -> dict[str, str]:
    """Page 2: each source's chips (a chip in is its switch on, one removed off, one not yet an item a new item, G1;
    each once, a value the multi-pick does not offer ignored, G3) and its Off pick, each plain switch, then "More
    outlets" without what is found or in the device, each once. Page 3: each box's name, fitted, an empty one the
    entity's name."""
    if page == "parts":
        added = False
        for index, entity in enumerate(sources(draft)):
            sent = user_input.get(on_field(index)) or []
            sent = [sent] if isinstance(sent, str) else list(sent)
            offered = chip_values(ctx, draft, entity)
            chips = [option for option in dict.fromkeys(sent) if option in offered]
            mine = of_source(draft, entity)
            for item in mine:
                item["on"] = item["option"] in chips
            have = {item["option"] for item in mine}
            new = [{"entity": entity, "option": option, "on": True} for option in chips if option not in have]
            draft["outlets"] += new
            added = added or bool(new)
        for index, outlet in enumerate(plains(draft)):
            outlet["on"] = bool(user_input.get(switch_field(index)))
        if added:  # a chip new to the draft joins its source, in its list order
            draft["outlets"] = ordered(ctx, draft, draft["outlets"])
        offs = draft.setdefault("offs", {})
        for index, entity in picks(ctx, draft):
            offs[entity] = user_input.get(off_field(index)) or None
        if draft.get("found"):
            draft["more"] = []
        else:
            picked_more = user_input.get(words.more) or []
            picked_more = [picked_more] if isinstance(picked_more, str) else list(picked_more)
            skip = {outlet["entity"] for outlet in draft["outlets"]} | set(ctx.used())
            draft["more"] = [entity for entity in dict.fromkeys(picked_more) if entity not in skip]
        errors = validate(ctx, page, draft, words)
        if not errors and draft.get("found"):
            _own_first(ctx, draft)
        return errors
    for index, one in enumerate(draft.get("boxes") or boxes(ctx, draft)):
        typed = str(user_input.get(name_field(index)) or "").strip()
        draft["names"][one] = fit(typed, MAX_NAME_LENGTH) if typed else own_name(ctx, draft, one)
    return validate(ctx, page, draft, words)


def _own_first(ctx: Any, draft: dict[str, Any]) -> None:
    """The "＋ Add switch from device" draft is no accessory of its own: it takes the first item going in as its
    entity (and option and Off), so the engine's model check of the draft checks a switch that goes in."""
    first = item_of(draft, going_in(draft)[0])
    draft["entity"] = first["entity"]
    draft.pop("option", None)
    draft.pop("off", None)
    if is_preset(first):
        draft.update(option=first["option"], off=off_of(ctx, draft, first))


def errors(ctx: Any, page: str, draft: dict[str, Any], code: str) -> dict[str, str]:
    """A model refusal: at the top."""
    return {"base": code}


# --- the pages ---


def rows(ctx: Any, page: str, draft: dict[str, Any], words: Words = OUTLET) -> tuple[dict[Any, Any], dict[str, Any]]:
    """Page 2: each source's multi-pick (labelled with its name, its switches on as chips) and its Off pick (R1), then a
    switch per plain outlet found, then "More outlets" (not on the "＋ Add switch from device" page). Page 3: the line,
    then a Name box per outlet going in (the order is kept in ``draft["boxes"]`` for the submit)."""
    fields: dict[Any, Any] = {}
    suggested: dict[str, Any] = {}
    if page == "parts":
        with_pick = dict(picks(ctx, draft))
        for index, entity in enumerate(sources(draft)):
            fields[vol.Optional(on_field(index))] = SelectSelector(SelectSelectorConfig(
                options=[{"value": option, "label": chip_label(ctx, draft, entity, option)}
                         for option in chip_values(ctx, draft, entity)],
                multiple=True, mode=SelectSelectorMode.DROPDOWN))
            if chips := [item["option"] for item in of_source(draft, entity) if item["on"]]:
                suggested[on_field(index)] = chips
            if index in with_pick:
                field, options = off_field(index), _pick_options(ctx, draft, entity)
                fields[vol.Optional(field)] = SelectSelector(SelectSelectorConfig(
                    options=options, mode=SelectSelectorMode.DROPDOWN))
                value = (draft.get("offs") or {}).get(entity)
                if value and value in (option["value"] for option in options):  # never one it no longer offers (N3)
                    suggested[field] = value
        for index, outlet in enumerate(plains(draft)):
            fields[vol.Optional(switch_field(index), default=outlet["on"])] = BooleanSelector()
        if draft.get("found"):
            return fields, suggested
        config = EntitySelectorConfig(domain=list(DOMAINS), multiple=True)
        exclude = list(dict.fromkeys([outlet["entity"] for outlet in draft["outlets"]] + ctx.used()))
        if exclude:
            config["exclude_entities"] = exclude
        fields[vol.Optional(words.more)] = EntitySelector(config)
        if draft["more"]:
            suggested[words.more] = list(draft["more"])
        return fields, suggested
    order = draft["boxes"] = boxes(ctx, draft)
    fields[vol.Optional(words.line)] = ctx.line(words.line_words)
    for index, one in enumerate(order):
        fields[vol.Optional(name_field(index))] = TextSelector()
        suggested[name_field(index)] = prefill(ctx, draft, one)
    return fields, suggested


def _pick_options(ctx: Any, draft: dict[str, Any], entity: str) -> list[dict[str, str]]:
    """The Off pick's options: each of the source's list as Home Assistant shows it, then "Back to regular …" when
    ``presets.regular`` offers it (a climate's history as the flow read it, ``ctx.recorded``), or when a switch of that
    climate already stores it (owner, 2026-12-09: a history past the recorder's keep must not take a saved pick away)."""
    attrs = ctx.attrs(entity)
    offered = regular(entity, attrs, ctx.recorded(entity, PRESET_ATTRIBUTE) if domain(entity) == CLIMATE else None)
    if not offered and domain(entity) == CLIMATE and NONE not in choices(entity, attrs):
        held = [*(draft.get("members") or ()), *([draft] if is_preset(draft) else []), *ctx.held()]
        offered = any(one.get("entity") == entity and is_preset(one) and picked(one.get("off")) == MODE
                      for one in held)
    return [{"value": value, "label": pick_label(value) or label(ctx, entity, value)}
            for value in pick_values(entity, listed_of(ctx, entity), offered)]


def picture(ctx: Any, page: str, draft: dict[str, Any], words: Words = OUTLET) -> str:
    """Page 2: one outlet found, the Outlet opened as before; two or more, the strip of every outlet found. Reopened
    from a summary row (a lone Outlet's, ``added``; a strip's, ``members``), only the outlets switched on are drawn: the
    device's others, listed off, are not in the device (owner, 2026-11-16). Page 3: the outlets going in, by the names
    they are prefilled with. One still picture per page."""
    if page == "parts":
        reopened = bool(draft.get("added")) or "members" in draft
        shown = [outlet for outlet in draft["outlets"] if outlet["on"] or not reopened]
        names = [shown_name(ctx, draft, item) for item in shown]
    else:
        shown = [item_of(draft, one) for one in going_in(draft)[:SLOTS]]
        names = [prefill(ctx, draft, item_key(item)) for item in shown]
    # A momentary source (S12) and a preset (D13) are drawn off, by the item: the names are re-sorted, and a reopened
    # strip's are not ``draft["entity"]``.
    ons = [not (is_momentary(item["entity"]) or is_preset(item)) for item in shown]
    if len(names) < 2:
        lone = {**draft, "name": names[0]} if names and page != "parts" else draft
        return accessory(lone, words.icon, ons[0] if ons else not (is_momentary(draft.get("entity")) or is_preset(draft)))
    order = sorted(range(len(names)), key=lambda index: name_key(names[index]))
    return strip_picture(draft["name"], [names[index] for index in order], [ons[index] for index in order])


def placeholders(ctx: Any, page: str, draft: dict[str, Any], words: Words = OUTLET) -> dict[str, str]:
    """The page's name, its picture, and the label of each plain switch or box drawn (the entity's name), each source's
    multi-pick (its name) and Off pick."""
    out = {"name": draft["name"], "picture": data_uri(picture(ctx, page, draft, words))}
    if page == "parts":
        out.update({label_key(switch_field(index)): shown_name(ctx, draft, outlet)
                    for index, outlet in enumerate(plains(draft))})
        out.update({label_key(on_field(index)): ctx.name(entity) for index, entity in enumerate(sources(draft))})
        out.update({f"{on_field(index)}_help": ON_WORDS for index, _ in enumerate(sources(draft))})
        out.update({label_key(off_field(index)): OFF_WORDS for index, _ in picks(ctx, draft)})
    else:
        out.update({label_key(name_field(index)): own_name(ctx, draft, one)
                    for index, one in enumerate(draft.get("boxes") or boxes(ctx, draft))})
    return out


# --- a strip's row ---


def ordered(ctx: Any, draft: dict[str, Any], items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Page 2's order (R6, R7): each source's options, the climates first, then the fans, then the dropdowns (each
    source in the order first met, G7), each in its source's own list order; then the plain switches by name."""
    plain = sorted((item for item in items if not is_preset(item)),
                   key=lambda item: name_key(shown_name(ctx, draft, item)))
    presets = [item for item in items if is_preset(item)]
    tiers = (CLIMATE, FAN, *DROPDOWNS)
    order = list(dict.fromkeys(item["entity"] for item in presets))
    order.sort(key=lambda entity: tiers.index(domain(entity)) if domain(entity) in tiers else len(tiers))
    out = []
    for entity in order:
        listed = listed_of(ctx, entity)
        mine = [item for item in presets if item["entity"] == entity]
        out += sorted(mine, key=lambda item: listed.index(item["option"]) if item["option"] in listed else len(listed))
    return out + plain


def listed(ctx: Any, held: list[dict[str, Any]], words: Words = OUTLET) -> list[dict[str, Any]]:
    """A reopened row's switches: the Outlets as the device holds them,
    on, and every other outlet found on the device of each of them that no accessory of the device holds, off, in
    page 2's order (``ordered``). The device is read each time the row opens, nothing is saved. At most ``SLOTS`` plain
    ones in all: the Outlets always have theirs, the off ones fill what is left, the first by name; the rest stay
    reachable through "More outlets". A preset switch's source's other options are its multi-pick's, not items
    (``chip_values``)."""
    own = [{"entity": member["entity"], "on": True, **({"option": member["option"]} if is_preset(member) else {})}
           for member in held]
    entities = list(dict.fromkeys(item["entity"] for item in own))
    room = max(SLOTS - sum(not is_preset(item) for item in own), 0)
    extra = others_on_device(ctx, entities, ctx.used(), words.fits)[:room]
    return ordered(ctx, {"members": held}, [*own, *({"entity": entity, "on": False} for entity in extra)])


def group(ctx: Any, held: list[dict[str, Any]], name: str, words: Words = OUTLET) -> dict[str, Any]:
    """The draft a strip's summary row opens (the engine's ``group`` hook): ``held`` is the strip's Outlets as the
    device holds them (copies, in the device's order), ``name`` the device's name, the page's name. Page 2 then draws a
    switch per Outlet, by name, all on, with the device's other outlets among them, off (``listed``), and "More outlets"
    empty. The draft carries the first Outlet's id, kind and entity (and option and Off), and the Outlets themselves
    (``members``), which ``accessories`` hands back as they were."""
    first = held[0]
    draft = {"id": first["id"], "kind": first["kind"], "entity": first["entity"], "name": name, "sources": {},
             "source_entities": [first["entity"]], "values": {}, "slots": {}, "options": {},
             "outlets": listed(ctx, held, words), "more": [], "names": {}, "members": deepcopy(held)}
    if is_preset(first):
        draft.update(option=first["option"], off=deepcopy(first.get("off")))
    seed_offs(ctx, draft)
    return draft


def reopen(ctx: Any, acc: dict[str, Any], words: Words = OUTLET) -> dict[str, Any]:
    """The draft a lone Outlet's summary row opens (the engine's ``reopen`` hook): the Outlet's copy as it was,
    its name kept, with its own switch on and the other outlets of its device listed off (``listed``). The engine does
    not call it for one whose entity is gone (that page is the engine's own)."""
    acc["outlets"] = listed(ctx, [acc], words)
    seed_offs(ctx, acc)
    return acc


# --- added ---


def accessories(ctx: Any, draft: dict[str, Any]) -> list[dict[str, Any]]:
    """The Outlet accessories this draft becomes (the engine's ``accessories`` hook): one per outlet going in, sorted by
    its name stripped (``tiles.name_key``). The draft's own entity is the draft itself (its id, and ``saved`` in
    Configure); every other is a new accessory with an id of its own. Each is a single Outlet: its one outlet found and
    on, nothing more picked, its name kept as given in ``name`` alone (``names`` empty, so a reopened one is prefilled
    with its ``name`` as it is then, ``prefill``). An Outlet of a reopened strip (``members``) is that Outlet as the
    device held it, its id, name and saved state kept. A preset switch carries its option and its Off (``off_of``);
    a preset switch of the device not on the page whose source's Off pick changed comes back too, with the new
    Off, under its own id, so the engine puts it back in place (third read 12)."""
    made = []
    held = members(draft)
    found = bool(draft.get("found"))
    for one in going_in(draft):
        item = item_of(draft, one)
        name = prefill(ctx, draft, one)
        if one in held:
            acc = deepcopy(held[one])
        elif one == own_key(draft) and not found:
            acc = deepcopy(draft)
            for page_only in PAGE_ONLY:
                acc.pop(page_only, None)
        else:
            acc = {"id": uuid4().hex, "kind": draft["kind"], "entity": item["entity"], "sources": {},
                   "source_entities": [item["entity"]], "values": {}, "slots": {}, "options": {}}
        if is_preset(item):
            acc.update(option=item["option"], off=off_of(ctx, draft, item))
        acc.update(name=name, outlets=[{"entity": item["entity"], "on": True,
                                        **({"option": item["option"]} if is_preset(item) else {})}],
                   more=[], names={})
        made.append(acc)
    offs = {entity: stored(value) for entity, value in (draft.get("offs") or {}).items() if value}
    for other in ctx.held():
        if is_preset(other) and other["entity"] in offs and other.get("off") != offs[other["entity"]] \
                and not other.get("main_gone"):
            made.append({**deepcopy(other), "off": offs[other["entity"]]})
    return sorted(made, key=lambda one: name_key(one["name"].strip()))
