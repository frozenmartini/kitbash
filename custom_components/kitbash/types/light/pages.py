"""The Light type's Add-flow pages: page 2 (slot ``parts``) for every Light.

A Light from a ``light`` entity: page 2 is its picture alone, the opened Light drawn with what the light has
(``pictures.shown_parts``), nothing ringed, and no field of the type's (the engine adds the Remove switch). One Next
adds it, and what is stored for it does not change (``options.encode``): ``apply`` stores nothing.

A Light from a power switch or an input_boolean: for each of Brightness, Hue, Saturation and
Color temperature, a divider between two parts, the part's switch, its dropdown (any number or input_number, shown
while the switch is on, no text inside), and the line of what the entity the page was drawn with becomes in
Home. No Power row: the power is page 1's pick.

Next: a switch on with its dropdown empty is refused there; else the model check; else the page is shown again
when this showing had a ring or a switch or a dropdown was changed on it (the engine's rule, through ``rings`` and
``watched``), otherwise the light is added.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

import voluptuous as vol
from homeassistant.helpers.selector import (
    BooleanSelector,
    ConstantSelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
)

from ...const import CONF_BRIGHTNESS, CONF_COLOR_TEMPERATURE, CONF_HUE, CONF_SATURATION
from ...control import MIRED_MAX, MIRED_MIN, mired_range, mired_to_kelvin, scale_from_range
from ...tiles import data_uri
from .parts import PART_DOMAINS, is_light
from .pictures import accessory, shown_parts
from .rules import PARTS, TOPS

PAGES: tuple[str, ...] = ("parts",)
# The model's refusals that land on a part's dropdown; any other code goes at the top. No refusal of the Light's model
# names one part today (its only source refusal, ``missing_accessory_source``, is any key's).
ERROR_PARTS: dict[str, str] = {}
# The unit after each part's HomeKit scale in its line.
UNITS = {CONF_HUE: "°"}


# --- routing ---


def slots(draft: dict[str, Any]) -> tuple[str, ...]:
    """Page 2 for every Light."""
    return ("parts",)


def next(page: str | None, draft: dict[str, Any]) -> str:  # noqa: A001 (the contract's name)
    """Straight to the device."""
    return "menu"


# --- the picture's parts and the engine's hooks ---


def first_showing(draft: dict[str, Any], page: str) -> bool:
    return (draft.get("shown") or {}).get(page) is None


def picture_parts(draft: dict[str, Any], first: bool) -> tuple[set[str], set[str]]:
    """The parts the picture draws and those it rings: as page 2 first opens, every part, each whose switch is off
    ringed; on every later showing, the parts whose switch is on, and ringed only a part listed in
    the draft's ``gone`` whose switch is on and whose dropdown is still empty."""
    on = {part for part in PARTS if draft["options"].get(part)}
    if first:
        return set(PARTS), set(PARTS) - on
    return on, {part for part in draft.get("gone") or () if part in on and not draft["sources"].get(part)}


def rings(ctx: Any, page: str, draft: dict[str, Any]) -> list[str]:
    """The engine's hook: what this showing of page 2 rings (any ring shows page 2 again on Next). A ``light`` entity's
    page rings nothing."""
    if is_light(draft):
        return []
    return sorted(picture_parts(draft, first_showing(draft, page))[1]) if page == "parts" else []


def watched(ctx: Any, page: str, draft: dict[str, Any]) -> dict[str, Any]:
    """The engine's hook: the picks whose change shows page 2 again, the four switches and the four dropdowns. A
    ``light`` entity's page has none, so one Next adds it."""
    if page != "parts" or is_light(draft):
        return {}
    return {**{part: bool(draft["options"].get(part)) for part in PARTS},
            **{ctx.source_field(part): draft["sources"].get(part) for part in PARTS}}


# --- Next ---


def validate(ctx: Any, page: str, draft: dict[str, Any]) -> dict[str, str]:
    """A switch on with its dropdown empty is refused on that dropdown. Hue and Saturation, both on,
    never come from the same number (owner, 2026-11-13): refused on Saturation's dropdown. A ``light`` entity's page has
    nothing to refuse."""
    if is_light(draft):
        return {}
    picked = {part: draft["sources"].get(part) for part in PARTS if draft["options"].get(part)}
    refused = {ctx.source_field(part): "add_pick_entity" for part, source in picked.items() if not source}
    if picked.get(CONF_HUE) and picked.get(CONF_HUE) == picked.get(CONF_SATURATION):
        refused[ctx.source_field(CONF_SATURATION)] = "add_same_as_hue"
    return refused


def apply(ctx: Any, page: str, draft: dict[str, Any], user_input: dict[str, Any]) -> dict[str, str]:
    """The submitted page into the draft: each switch into ``options``; each dropdown's entity into ``sources`` for a
    part whose switch is on (a part switched off keeps what it held, and is not stored: ``options.encode``). A
    ``light`` entity's page stores nothing and leaves ``draft["options"]`` alone (``dimmable`` is what the device
    picture reads, and what ``options.encode`` stores)."""
    if is_light(draft):
        return {}
    switches = {part: bool(user_input.get(part)) for part in PARTS}
    draft["options"] = {**switches, "dimmable": switches[CONF_BRIGHTNESS]}  # the device picture
    for part in PARTS:
        if switches[part]:
            draft["sources"][part] = user_input.get(ctx.source_field(part)) or None
    return validate(ctx, page, draft)


def errors(ctx: Any, page: str, draft: dict[str, Any], code: str) -> dict[str, str]:
    """A model refusal: at the part's dropdown it names, else at the top."""
    part = ERROR_PARTS.get(code)
    return {ctx.source_field(part) if part else "base": code}


# --- the rows ---


def number_text(value: Any) -> str:
    """A number in a line: thousands with a comma, no trailing zeros."""
    text = format(Decimal(str(value)).normalize(), ",f")
    return "0" if text in ("-0", "") else text


def line_text(part: str, low: Any, high: Any) -> str | None:
    """What a number of range ``low`` to ``high`` becomes in Home as the part: "0 – 100 → 0 – 100%",
    "0 – 360 → 0 – 360°", "1,000 – 10,000 K → 2,000 – 7,142 K". None when the range cannot be read."""
    bottom = scale_from_range(low, low, high, 1)
    if bottom is None:
        return None
    left = f"{number_text(low)} – {number_text(high)}"
    if part == CONF_COLOR_TEMPERATURE:
        lowest, highest = mired_range(low, high, (MIRED_MIN, MIRED_MAX))
        return f"{left} K → {number_text(mired_to_kelvin(highest))} – {number_text(mired_to_kelvin(lowest))} K"
    top = TOPS.get(part, 100)
    return (f"{left} → {number_text(scale_from_range(low, low, high, top))} – "
            f"{number_text(scale_from_range(high, low, high, top))}{UNITS.get(part, '%')}")


def line(ctx: Any, part: str, entity_id: str | None) -> str | None:
    """The line of an entity: its own min and max, as the part."""
    if not entity_id:
        return None
    attrs = ctx.attrs(entity_id)
    return line_text(part, attrs.get("min"), attrs.get("max"))


def rows(ctx: Any, page: str, draft: dict[str, Any]) -> tuple[dict[Any, Any], dict[str, Any]]:
    """The page's fields and suggested values (an older HA shows every field, and no divider). A ``light``
    entity's page draws no field and suggests no value."""
    if is_light(draft):
        return {}, {}
    fields: dict[Any, Any] = {}
    suggested: dict[str, Any] = {}
    for index, part in enumerate(PARTS):
        if index and ctx.modern:  # a grey rule between two parts, on the 2026.11 frontend
            fields[vol.Optional(f"{part}_rule")] = ctx.Divider(ConstantSelectorConfig(value=True))
        fields[vol.Optional(part, default=bool(draft["options"].get(part)))] = BooleanSelector()
        picker = ctx.source_field(part)
        fields[ctx.visible_marker(picker, {"field": part, "value": True})] = EntitySelector(
            EntitySelectorConfig(domain=list(PART_DOMAINS)))
        drawn = draft["sources"].get(part)
        if drawn:
            suggested[picker] = drawn
        if (text := line(ctx, part, drawn)) is not None:  # only the entity the page is drawn with
            fields[ctx.visible_marker(f"{part}_line", {"field": picker, "value": drawn})] = ctx.line(text)
    return fields, suggested


def placeholders(ctx: Any, page: str, draft: dict[str, Any]) -> dict[str, str]:
    """The page's name and picture, drawn after ``rows``: the opened Light with the parts ``picture_parts`` gives.
    A ``light`` entity's: the parts the light has, nothing ringed, on every showing."""
    if is_light(draft):
        return {"name": draft["name"], "picture": data_uri(accessory(ctx, draft, shown_parts(ctx, draft), set()))}
    shown, marked = picture_parts(draft, first_showing(draft, page))
    return {"name": draft["name"], "picture": data_uri(accessory(ctx, draft, shown, marked))}
