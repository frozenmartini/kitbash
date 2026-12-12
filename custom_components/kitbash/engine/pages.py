# Copyright (C) 2026 frozenmartini
# SPDX-License-Identifier: GPL-3.0-only
#
# Additional term under GPL-3.0 section 7(b): every picture drawn with this file carries the attribution comment
# tiles.ATTRIBUTION. Copies and modified versions of this file must keep it, unchanged, in every picture they make.

"""The look of the Add flow's pages: the field helpers every type's pages draw with,
the plain-form fallback before HA 2026.11, page 1's fields and pictures, and the device picture's composition.

Type-blind: page 1 is generated from ``registry.types()``, one slot per type (``n`` = ``registry.slot``): the fields
``device_<n>``, ``entity_<n>``, their grey copies ``device_locked_<n>``, ``entity_locked_<n>``, and the placeholders
``picture_<n>`` (the type's tile) and ``type_<n>`` (its label), so ``strings.json`` labels every slot with generic
keys and a type adds none. The device picture asks each accessory's type for its parts of it. A type's own pages reach these helpers through the engine's context (``ctx``).

**``VisibleOptional`` is looked up here, at call time.** HA 2026.11 and later give the markers a ``visible`` condition;
older HA has none and every field shows (``modern()`` False). A test patches the name on this module.
"""

from __future__ import annotations

from base64 import b64encode
import math
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.const import CONF_NAME
from homeassistant.helpers.selector import (
    ConstantSelector,
    ConstantSelectorConfig,
    DeviceSelector,
    DeviceSelectorConfig,
    EntityFilterSelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)

from ..model import _trim
from ..types import published_kinds
from ..tiles import (
    GAP,
    TILE_BOX,
    TILE_PX,
    VIEW_BOX,
    VIEW_H,
    VIEW_W,
    canvas,
    count_line,
    data_uri,
    group_small_rows,
    small_tiles,
    small_tiles_height,
    strip_order,
    strip_window,
)
from .registry import get, pictures, slot, types

try:  # HA 2026.11 and later: markers that take a ``visible`` condition.
    from homeassistant.data_entry_flow import Optional as VisibleOptional
except ImportError:  # older HA: every field shows
    VisibleOptional = None
try:  # HA 2026.9 and later (the ``hacs.json`` minimum): a collapsible section of a form.
    from homeassistant.data_entry_flow import section as Section
except ImportError:  # an HA without it: the caller puts the same fields on the page unnested
    Section = None

# Page 1's Device type field.
CONF_KIND = "kind"
# Device type starts on Kitbash, which holds no device: the logo where the tile goes and both pickers grey until a
# type is picked (owner, 2026-11-04).
KIND_START = "kitbash"
# The brand icon, as wide as a picture in a field's help. Read at import, which HA runs off the loop.
KITBASH_LOGO = data_uri(
    '<svg xmlns="http://www.w3.org/2000/svg" width="120" height="120" viewBox="0 0 256 256">'
    '<image href="data:image/png;base64,'
    + b64encode((Path(__file__).parent.parent / "brand" / "icon.png").read_bytes()).decode("ascii")
    + '" width="256" height="256"/></svg>')
# A picker's grey copy: shown in its place while the other picker holds a pick.
LOCKED = "_locked"
# Kitbash's own grey pickers and logo, shown while Device type is on Kitbash: ``start_device_locked``,
# ``start_entity_locked`` and the placeholder ``start_picture`` (no type's words).
START = "start"
# A device picked in Choose device is carried as ``device:<id>``.
DEVICE_PICK = "device:"
# Page 1's dropdown under Choose device, for a device with two or more unused mains (a type's ``MAIN.pick_among``).
MAIN_PICK = "main_pick"
# Page 1's "Power switch" dropdown under Choose device, for a device whose type's ``parts.power_among`` gives choices
# (owner, 2026-11-16); it starts empty, and Next with it empty is refused on it.
POWER_PICK = "power_pick"
# Page 1's tile name before anything is added.
DEFAULT_NAME = "Your device"


def modern() -> bool:
    """Whether HA can hide fields (2026.11 ``visible``); read when asked, so a patched module is met."""
    return VisibleOptional is not None


# --- the field helpers (``ctx`` hands these to a type's pages) ---


def source_field(part: str) -> str:
    return f"{part}_source"


def slot_field(part: str, name: str, index: int) -> str:
    """One prepared entity's field on page 2: its ``detail`` line."""
    return f"{part}_{name}_{index}"


def value_field(part: str, name: str) -> str:
    """One of a part's two value pickers on page 3."""
    return f"{part}_{name}"


def visible_marker(key: str, visible: Any, **kwargs: Any) -> vol.Optional:
    """A field shown only when ``visible`` matches, where HA can hide fields; else always shown."""
    if VisibleOptional is None:
        return vol.Optional(key, **kwargs)
    return VisibleOptional(key, visible=visible, **kwargs)


def section(fields: dict[Any, Any], collapsed: bool = True) -> Any:
    """A collapsible section holding ``fields`` (``data_entry_flow.section``, HA 2026.9 and later), closed when
    ``collapsed``; None where HA has no sections (``Section`` is read when asked, so a patched module is met). The
    caller decides what None means, normally the same fields put on the page unnested:

        box = ctx.section(inner, collapsed=True)
        fields.update({vol.Required("level_knob"): box} if box is not None else inner)

    - **A "shown while" condition cannot cross a section's border.** Inside, a field's ``visible`` sees only the
      section's own values (the frontend's ``ha-form`` and Core's ``data_entry_flow`` run one form per section);
      outside, no field can depend on one inside. ``visible_marker`` works between the section's own fields only.
    - **Suggested values stay flat.** The type's ``rows`` returns them as for any field; the engine's page shell
      (``_add_page``) nests a section's under its key (``nest_suggested``), as HA's ``add_suggested_values_to_schema``
      reads them.
    - **Submitted values arrive flat.** HA returns ``{key: {field: value}}``; ``_add_page`` lifts each section's
      values to the top level (``lift_sections``) before the type's ``apply``, so ``apply`` reads the same keys on
      every HA. A section's field names must therefore be unique on the page, and the section's own key is never
      read.
    - The header and each field's label and help are ``strings.json``'s ``sections.<key>.name`` and
      ``sections.<key>.data`` / ``data_description``; the header takes the page's placeholders."""
    if Section is None:
        return None
    return Section(vol.Schema(fields), {"collapsed": collapsed})


def is_section(value: Any) -> bool:
    return Section is not None and isinstance(value, Section)


def nest_suggested(fields: dict[Any, Any], suggested: dict[str, Any]) -> dict[str, Any]:
    """``suggested`` with each section's values moved under the section's key (``section``)."""
    out = dict(suggested)
    for key, value in fields.items():
        if is_section(value):
            inner = [str(getattr(field, "schema", field)) for field in value.schema.schema]
            out[str(getattr(key, "schema", key))] = {name: out.pop(name) for name in inner if name in out}
    return out


def lift_sections(user_input: dict[str, Any]) -> dict[str, Any]:
    """A submitted form with each section's values lifted to the top level and its key dropped (``section``): a
    value that is a dict is a section's, as no selector on these pages submits a dict."""
    out = {key: value for key, value in user_input.items() if not isinstance(value, dict)}
    for value in user_input.values():
        if isinstance(value, dict):
            out.update(value)
    return out


def _num(value: Any) -> float | None:
    """A finite number, or None."""
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _shown(value: Any) -> str:
    """A value in a line: as a label, "--" when there is none."""
    return "--" if value is None else _trim(value)


def _line(text: str) -> ConstantSelector:
    """A line of plain text in the form: a constant shows its label and nothing else."""
    return ConstantSelector(ConstantSelectorConfig(label=text, value=True))


def _default(value: Any) -> dict[str, Any]:
    """A field's default, only when there is one."""
    return {} if value is None else {"default": value}


def _box(low: float | None, high: float | None, step: float | None) -> NumberSelector:
    """A number box, bounded where the bounds are known."""
    config = {key: value for key, value in (("min", low), ("max", high)) if value is not None}
    return NumberSelector(NumberSelectorConfig(**config, step=step or "any", mode=NumberSelectorMode.BOX))


class _Divider(ConstantSelector):
    """HA's form divider (the frontend's ``ha-form-divider``), a light grey rule across the form.
    Core sends a selector as ``serialize()`` returns it; this one validates as a constant."""

    def serialize(self) -> dict[str, Any]:
        return {"type": "divider"}


# --- page 1: Name, Device type, then a device or an entity per type ---


def device_field(type_id: str, locked: bool = False) -> str:
    """The type's Choose device field on page 1 (``locked``: its grey copy)."""
    return f"device{LOCKED if locked else ''}_{slot(type_id)}"


def entity_field(type_id: str, locked: bool = False) -> str:
    """The type's Choose entity field on page 1 (``locked``: its grey copy)."""
    return f"entity{LOCKED if locked else ''}_{slot(type_id)}"


def picture_key(type_id: str) -> str:
    """The placeholder holding the type's tile on page 1."""
    return f"picture_{slot(type_id)}"


def type_key(type_id: str) -> str:
    """The placeholder holding the type's label on page 1 (its tile's alt text)."""
    return f"type_{slot(type_id)}"


def type_list() -> str:
    """Every type's label as one phrase, the first capitalised: "Fan, light or thermostat"."""
    labels = [type_.label if index == 0 else type_.label.lower() for index, type_ in enumerate(types())]
    return labels[0] if len(labels) == 1 else f"{', '.join(labels[:-1])} or {labels[-1]}"


def pick_domains(type_: Any) -> tuple[str, ...]:
    """The entities Choose entity offers for the type: its main's domains, then every part picker's."""
    parts = type_.parts
    return tuple(dict.fromkeys(parts.MAIN.domains + sum(parts.ADD_DOMAINS.values(), ())))


def _entity_filters(spec: Any) -> Any:
    """A ``MainPart.device_filter`` as HA's filter: one ``EntityFilterSelectorConfig`` per dict (a list stays a list)."""
    if isinstance(spec, list):
        return [EntityFilterSelectorConfig(**one) for one in spec]
    return EntityFilterSelectorConfig(**spec)


def picker(type_: Any, field: str, used: list[str], locked: bool = False) -> DeviceSelector | EntitySelector:
    """One of page 1's pickers, HA's own with search (owner, 2026-11-04): devices with the type's main entity, or the
    entities the type can use less those the device uses. ``locked`` is its grey copy. HA's device picker can't leave
    a device out; Next refuses a used one."""
    main = type_.parts.MAIN
    is_device = field == device_field(type_.id)
    if is_device:
        spec = main.device_filter if main.device_filter is not None else {"domain": main.domains[0]}
        config = DeviceSelectorConfig(entity=_entity_filters(spec))
    else:
        config = EntitySelectorConfig(domain=list(pick_domains(type_)))
        if used:
            config["exclude_entities"] = list(used)
    if locked:
        config["read_only"] = True
    return DeviceSelector(config) if is_device else EntitySelector(config)


def page_one_fields(first: bool, used: list[str], user_input: dict[str, Any] | None,
                    pick_among: list[dict[str, str]],
                    dev_starts: dict[str, tuple[str, str]] | None = None,
                    power_among: list[dict[str, str]] | None = None) -> dict[Any, Any]:
    """Page 1's fields: Name (first page only), Device type, Kitbash's grey pickers (2026.11), then per type Choose
    device and Choose entity, each with its grey copy; ``pick_among`` (``{value, label}`` options) is the dropdown
    under the submitted type's Choose device, and ``power_among`` the "Power switch" one in the same place (the caller
    gives one or the other, never both). ``dev_starts`` (value -> (label, step id), the host's dev-only starts the
    flow offers) end the Device type list, each label shown as written; they have no pickers."""
    fields: dict[Any, Any] = {}
    if first:
        fields[vol.Optional(CONF_NAME)] = TextSelector()
    # Labelled here too: an app still holding the old translations shows the label, not the type id.
    fields[vol.Required(CONF_KIND, default=KIND_START)] = SelectSelector(
        SelectSelectorConfig(options=[{"value": KIND_START, "label": "Kitbash"},
                                      *({"value": type_.id, "label": type_.label} for type_ in types()),
                                      *({"value": value, "label": label}
                                        for value, (label, _step) in (dev_starts or {}).items())],
                             mode=SelectSelectorMode.DROPDOWN, translation_key="add_type"))
    if VisibleOptional is not None:  # Kitbash's grey pickers, every type's, the logo under them
        on_start = [{"field": CONF_KIND, "value": KIND_START}]
        fields[visible_marker(START + "_device" + LOCKED, on_start)] = DeviceSelector(DeviceSelectorConfig(
            entity=EntityFilterSelectorConfig(domain=list(dict.fromkeys(
                type_.parts.MAIN.domains[0] for type_ in types()))),
            read_only=True))
        fields[visible_marker(START + "_entity" + LOCKED, on_start)] = EntitySelector(EntitySelectorConfig(
            domain=list(dict.fromkeys(sum((pick_domains(type_) for type_ in types()), ()))), read_only=True))
    for type_ in types():
        of_kind = {"field": CONF_KIND, "value": type_.id}
        device, entity = device_field(type_.id), entity_field(type_.id)
        grey = {device: device_field(type_.id, locked=True), entity: entity_field(type_.id, locked=True)}
        for field, other in ((device, entity), (entity, device)):
            fields[visible_marker(field, [of_kind, {"field": other, "operator": "not_exists"}])] = (
                picker(type_, field, used))
            if pick_among and type_.id == user_input[CONF_KIND] and field == device:
                # Under Choose device, the first unused filled in; hidden once the device changes.
                fields[visible_marker(MAIN_PICK, [of_kind, {"field": field, "value": user_input[field]}])] = (
                    SelectSelector(SelectSelectorConfig(options=pick_among, mode=SelectSelectorMode.DROPDOWN)))
            elif power_among and type_.id == user_input[CONF_KIND] and field == device:
                # The same place and the same hiding; it starts empty (the caller suggests no value).
                fields[visible_marker(POWER_PICK, [of_kind, {"field": field, "value": user_input[field]}])] = (
                    SelectSelector(SelectSelectorConfig(options=power_among, mode=SelectSelectorMode.DROPDOWN)))
            if VisibleOptional is not None:  # older HA can't hide it, so it has no copy to swap in
                fields[visible_marker(grey[field], [of_kind, {"field": other, "operator": "exists"}])] = (
                    picker(type_, field, used, locked=True))
    return fields


def page_one_placeholders(ctx: Any, first: bool, name: str, no_type: str | None = None) -> dict[str, str]:
    """Page 1's placeholders: each type's tile (named ``name`` on the first page, the type's label after) and label,
    and the logo. ``no_type``, the type whose main was not found, gives ``add_no_type``'s ``{type}``: its
    ``MAIN.noun``."""
    placeholders = {}
    for type_ in types():
        placeholders[picture_key(type_.id)] = data_uri(pictures(type_.id).tile(ctx, name if first else type_.label))
        placeholders[type_key(type_.id)] = type_.label
    placeholders[START + "_picture"] = KITBASH_LOGO
    if no_type is not None:
        placeholders["type"] = get(no_type).parts.MAIN.noun
    return placeholders


# --- the device picture ---


def _strip_cell(drawer: Any, acc: dict[str, Any], state: Any, kinds: tuple[str, ...]) -> Any:
    """One accessory's cell in the strip: the type's ``strip`` given the device's kinds, when it has one; else its tall
    ``control``, else its own ``block``."""
    if (strip := getattr(drawer, "strip", None)) is not None:
        return strip(acc, state, kinds)
    control = drawer.control(state)
    return control if control is not None else drawer.block(acc, state)


def _published(acc: dict[str, Any], drawer: Any, names: list[str] | None, index: int) -> str:
    """The name an accessory publishes, as the phone sorts it: Save's name (``names``, when given) through its type's
    ``published_name`` (the Fan's ASCII-only clean-up), else stripped."""
    name = acc["name"] if names is None else names[index]
    return getattr(drawer, "published_name", str.strip)(name)


def device_picture(ctx: Any, accessories: list[dict[str, Any]], name: str | None = None,
                   names: list[str] | None = None) -> str:
    """The device: its tile and the tile opened; with more than one accessory, what it holds as the Home app's small
    tiles under the tile (owner, 2026-11-04), each titled with its accessory's name (the grouped tile of Outlets "Outlet × N").
    The primary's type draws the tile. A device of one accessory shows that
    accessory's own opened view and its own status. A device of several shows the count line as the tile's status
    and a window onto one strip of every accessory's block: a type's ``strip`` cell (given the device's
    kinds as it publishes them, ``types.published_kinds``), else its tall ``control``, else its own ``block``, as the phone orders them (``tiles.strip_order``: the
    primary, then the rest by the name each publishes, ``_published``), except that a ``block`` (a Thermostat's dial) is always drawn at the top (``tiles._strip``). Opened, its line is the count too, unless the primary's type ``LEADS_LINE``: then
    the readings each accessory's ``line_part`` gives, in the device's order, joined by " · ", when another accessory
    than the primary gives one, else the count (iOS 27.2: a Thermostat first reads "Current 78° · Speed 60%" with a Fan;
    a Light or an Outlet adds nothing, so the line stays "4 On"; owner, 2026-11-14 and 2026-11-16). Each accessory's state is drawn
    once, in accessory order. ``name``, given, is the device's name on the tile and the opened view, in place of the
    primary's (a saved device's title). ``names``, given, are the accessories' names as Save will
    publish them, one per accessory (a repeated name gets its type added), and the strip sorts by them; what is
    drawn keeps each accessory's own name."""
    drawn = []
    for acc in accessories:
        drawer = pictures(acc["kind"])
        state = drawer.device_state(ctx, acc)
        drawn.append((acc, drawer, state, drawer.status(state)))
    primary, drawer, state, status = drawn[0]
    name = primary["name"] if name is None else name
    if len(drawn) == 1:
        first = drawer.device_tile(name, primary, state, status)
        inside = drawer.opened(name, primary, state, status)
    else:
        count = count_line(one.on(its) for _, one, its, _ in drawn)
        # As the device publishes them (``types.published_kinds``: a Switch among Switches and Outlets is an Outlet):
        # every hook below and the small tiles' grouping read these, never the stored kinds.
        kinds = published_kinds(acc["kind"] for acc in accessories)
        # A primary's type that draws its tile by the device's kinds (the Outlet's power strip) has ``device_tile_in``.
        if (tile_in := getattr(drawer, "device_tile_in", None)) is not None:
            first = tile_in(name, primary, state, count, kinds)
        else:
            first = drawer.device_tile(name, primary, state, count)
        order = strip_order(list(enumerate(drawn)),
                            lambda item: _published(item[1][0], item[1][1], names, item[0]))
        blocks = [_strip_cell(one, acc, its, kinds) for _, (acc, one, its, _) in order]
        line = count
        if getattr(drawer, "LEADS_LINE", False):
            readings = [hook(its) if (hook := getattr(one, "line_part", None)) is not None else None
                        for _, one, its, _ in drawn]
            # The readings line needs a reading from another accessory beside the primary's own: with none the line is
            # the count (measured on an iPhone, 2026-11-16: a Thermostat with Outlets only reads "4 On").
            if any(readings[1:]):
                line = " · ".join(part for part in readings if part)
        inside = strip_window(name, line, blocks)
    zones = [
        (0, 0, TILE_PX, TILE_PX, TILE_BOX, first),
        (TILE_PX + GAP, 0, VIEW_W, VIEW_H, VIEW_BOX, inside),
    ]
    height = VIEW_H
    if len(drawn) > 1:
        # Each small tile is the accessory as the device publishes it: a Switch published as an Outlet is an Outlet's.
        # Each tile is titled with the accessory's own name, not its type's label (owner, 2026-11-16); the one grouped
        # tile of Outlets is written from the types' labels.
        rows = [(get(kind).icon, acc["name"], its_status, *one.row(its))
                for (acc, one, its, its_status), kind in zip(drawn, kinds, strict=True)]
        rows = group_small_rows(rows, kinds, [one.on(its) for _, one, its, _ in drawn],
                                [get(kind).label for kind in kinds])
        below = small_tiles_height(len(rows))
        zones.append((0, TILE_PX + GAP, TILE_PX, below, f"0 0 150 {below}", small_tiles(rows)))
        height = max(height, TILE_PX + GAP + below)
    return canvas(zones, height)
