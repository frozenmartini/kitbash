"""The Fan type's Add-flow pages: page 2 (slot ``parts``: the switches, each part's picker, the two value pickers of the
entity it is drawn with, and the lines) and page 3 (slot ``values``: each part's entity, its line and the two value
pickers). The step shells, the model check and the routing are the engine's.

Page 2 draws every part's switch (owner, 2026-11-11): on for a part found with confidence, else off
(``parts.new_draft``); each part's picker lists every entity of the part's kinds.

Page 2 is the Fan's only page: Next adds the fan, or shows page 2 again when this
showing had a ring or a switch or an entity was changed (the engine's rule, through ``rings`` and ``watched``). Page 3's
code stays, reached by no submit.

The value-pair functions live in ``options.py`` (``encode`` needs them) and are re-exported here.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.helpers.selector import (
    BooleanSelector,
    ConstantSelectorConfig,
    EntityFilterSelectorConfig,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from ...const import CONF_DIRECTION, CONF_MODE, CONF_OSCILLATE, CONF_SPEED
from ...model import ModelError, _build_direction, _build_oscillate, _build_speed, _trim, speed_levels
from ...tiles import data_uri
from ..contract import switched_on
from .options import (  # noqa: F401  (public seams of the pages)
    default_values,
    manual_optional,
    needs_values,
    opening_values,
    part_source,
    two_state,
    value_options,
    values_for,
    values_of,
)
from .parts import ADD_DOMAINS, PARTS, SWITCHES, VALUE_KEYS, part_filter
from .pictures import accessory

PAGES = ("parts", "values")
# Page 3's heading for each part, then the entity's name.
PART_TITLES = {CONF_SPEED: "Speed", CONF_OSCILLATE: "Oscillate", CONF_DIRECTION: "Direction", CONF_MODE: "Manual / Auto"}
# A line's icons (owner, 2026-11-04). A constant field is plain text in HA, so they are
# emoji and symbols, drawn in the phone's own font.
ICONS = {CONF_SPEED: "🎚️", CONF_OSCILLATE: "↔️", CONF_DIRECTION: "🔄", CONF_MODE: "🅰️"}
# "New selection. Pick a value." (owner's words, 2026-11-16) in HA's blue info box (owner, 2026-11-16): the look of the refused page's red "Pick a value." box, under every blank field of page 2
# when the page comes back changed. A field's help is drawn through ``ha-markdown``, whose sanitiser lets
# ``ha-alert`` with ``alert-type`` through (frontend ``show-dialog-config-flow.ts``, ``markdown-worker.ts``).
# strings.json can hold no HTML (hassfest), so each help is a placeholder (``help_key``) filled here: the box for a
# blank field, an empty string for every other (HA's frontend draws an empty help as nothing).
NEW_LINE = '<ha-alert alert-type="info">New selection. Pick a value.</ha-alert>'
# The model's refusals that land on a part's picker on page 2 (the old review's ``ERROR_FIELD`` entries whose
# field is a fan part); any other code goes at the top.
ERROR_PARTS = {
    "bad_speed_source": CONF_SPEED,
    "select_without_options": CONF_SPEED,
    "bad_direction_source": CONF_DIRECTION,
    "direction_options": CONF_DIRECTION,
    "bad_oscillate_source": CONF_OSCILLATE,
    "bad_mode_source": CONF_MODE,
}


# --- routing ---


def slots(draft: dict[str, Any]) -> tuple[str, ...]:
    """A fan opens on page 2 alone."""
    return ("parts",)


def next(page: str, draft: dict[str, Any]) -> str:  # noqa: A001 (the contract's name)
    """The device, from page 2 (and from page 3, which no submit reaches)."""
    return "menu"


def drawn_sources(ctx: Any, draft: dict[str, Any]) -> dict[str, str | None]:
    """Each part's entity as page 2 was last drawn with it: the engine's record of that showing (``watched``); before
    any showing, the draft's."""
    record = ((draft.get("shown") or {}).get("parts") or {}).get("watched")
    if record is None:
        return {part: draft["sources"].get(part) for part in PARTS}
    return {part: record.get(ctx.source_field(part)) for part in PARTS}


def picks_values(ctx: Any, part: str, source: str | None) -> bool:
    """Whether page 2 draws the part's two value pickers for this entity: every entity whose values are picked, but the
    fan's own Oscillate and Direction, which have nothing to pick."""
    return needs_values(ctx, part, source) and not (part != CONF_MODE and source.startswith("fan."))


def value_missing(ctx: Any, draft: dict[str, Any], part: str) -> bool:
    """A part whose entity's values are picked, with one it needs still empty (a fan's Manual may stay empty)."""
    source = draft["sources"].get(part)
    if not picks_values(ctx, part, source):
        return False
    values = draft["values"].get(part) or {}
    first, second = VALUE_KEYS[part]
    return (values.get("entity_id") != source or values.get(first) is None
            or (values.get(second) is None and not manual_optional(part, source)))


def ring_set(ctx: Any, draft: dict[str, Any], first: bool) -> set[str]:
    """The switches ringed on page 2's picture: as it first opens, every switch that opens off or opens on with a
    needed value empty; on every later showing, only a switch that is on with a needed value empty, and a part the draft lists in ``gone`` that is on with its picker still empty. Speed never."""
    ringed = {switch for part, switch in PARTS.items() if switch
              and (value_missing(ctx, draft, part) if draft["options"].get(switch) else first)}
    if not first:
        ringed |= {PARTS[part] for part in draft.get("gone") or () if PARTS.get(part)
                   and draft["options"].get(PARTS[part]) and not draft["sources"].get(part)}
    return ringed


def first_showing(draft: dict[str, Any], page: str) -> bool:
    return (draft.get("shown") or {}).get(page) is None


def rings(ctx: Any, page: str, draft: dict[str, Any]) -> list[str]:
    """The engine's hook: what this showing of page 2 rings (any ring shows page 2 again on Next); page 3 none."""
    return sorted(ring_set(ctx, draft, first_showing(draft, page))) if page == "parts" else []


def watched(ctx: Any, page: str, draft: dict[str, Any]) -> dict[str, Any]:
    """The engine's hook: the picks whose change shows page 2 again, the three switches and the four entity pickers
    (a value changed alone does not); page 3 none."""
    if page != "parts":
        return {}
    return {**{switch: bool(draft["options"].get(switch)) for switch in SWITCHES},
            **{ctx.source_field(part): draft["sources"].get(part) for part in PARTS}}


def help_key(field: str) -> str:
    """The placeholder holding a page-2 field's help text (``NEW_LINE`` or empty)."""
    return f"{field}_help"


def help_fields(ctx: Any) -> list[str]:
    """Every page-2 field that can carry ``NEW_LINE``: each switched part's picker and its value pickers."""
    out = []
    for part, switch in PARTS.items():
        if switch is None:
            continue
        out.append(ctx.source_field(part))
        out += [ctx.value_field(part, name) for name in VALUE_KEYS.get(part, ())]
    return out


def new_fields(ctx: Any, draft: dict[str, Any]) -> list[str]:
    """The fields of page 2 that carry ``NEW_LINE`` on this showing, read
    against the previous showing's record (``draft["shown"]["parts"]["watched"]``, still the previous one while ``rows``
    and ``placeholders`` run).

    When: only on a showing after the page came back changed, a switch or an entity picker differing from the record
    (``watched``, the engine's own rule for showing it again). None as the page first opens (no record), none on a
    showing with nothing changed (a ring alone), and none on a refused page, so HA's red boxes are the page's only
    boxes: one refused for its values (``validate``, the same check ``apply`` ran) or by the model (``ctx.refused``).

    Which: every blank field of that showing. For each part whose switch is on: its entity picker while empty; else,
    when its value pickers are drawn (``picks_values``), each one with no value held for that entity, but a fan's own
    Manual, which may stay empty (``manual_optional``). Speed has no switch and no help, so it never has one."""
    record = ((draft.get("shown") or {}).get("parts") or {}).get("watched")
    if (record is None or ctx.refused or watched(ctx, "parts", draft) == record
            or validate(ctx, "parts", draft)):
        return []
    found = []
    for part, switch in PARTS.items():
        if switch is None or not draft["options"].get(switch):
            continue
        source = draft["sources"].get(part)
        if not source:
            found.append(ctx.source_field(part))
            continue
        if not picks_values(ctx, part, source):
            continue
        values = draft["values"].get(part) or {}
        held = values if values.get("entity_id") == source else {}
        second = VALUE_KEYS[part][1]
        found += [ctx.value_field(part, name) for name in VALUE_KEYS[part] if held.get(name) is None
                  and not (name == second and manual_optional(part, source))]
    return found


# --- what page 3 offers and what a line says ---


def on_parts(draft: dict[str, Any]) -> list[tuple[str, str | None]]:
    """The parts switched on (those with no switch always), each with its entity."""
    return [(part, draft["sources"].get(part)) for part, switch in PARTS.items()
            if switch is None or draft["options"].get(switch)]


def value_label(part: str, source: str, value: Any) -> str:
    return dict(two_state(part, source) or ()).get(value) or _trim(value)


def value_picker(ctx: Any, part: str, source: str) -> SelectSelector | NumberSelector:
    """One of the source's own values: a two-state pair, a select's options, a fan's presets, or a number in its
    range."""
    from ...sources import number_info

    if pair := two_state(part, source):
        options = [{"value": value, "label": label} for value, label in pair]
        return SelectSelector(SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN))
    if (options := value_options(ctx, part, source)) is None:
        info = number_info(ctx.hass, source)
        return NumberSelector(NumberSelectorConfig(min=info.minimum, max=info.maximum, step=info.step or "any",
                                                   mode=NumberSelectorMode.BOX))
    return SelectSelector(SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN))


def line_icon(page: int) -> Any:
    """A line's icon with its space after it: none on page 2 (owner, 2026-11-12), as it was on page 3."""
    return (lambda mark: "") if page == 2 else (lambda mark: f"{mark} ")


def line(ctx: Any, draft: dict[str, Any], part: str, source: str | None, page: int) -> str:
    """What one entity maps to for the part, as icons and a few words (owner, 2026-11-04), read from the entity as
    the model reads it. On page 3 it lists the values to pick from. On page 2 the same words with no icon (owner,
    2026-11-12)."""
    icon = line_icon(page)
    if not source:
        return f"{icon('⏻')}On / off only" if part == CONF_SPEED else "—"
    try:
        return line_text(ctx, draft, part, source, page)
    except ModelError as err:
        return f"{icon('⚠️')}{err}"


def line_text(ctx: Any, draft: dict[str, Any], part: str, source: str, page: int) -> str:
    from ...sources import fan_info, mqtt_speed_range, number_info, select_info

    hass = ctx.hass
    icon = line_icon(page)
    if page != 2 and part != CONF_SPEED and (values := values_for(ctx, draft, part, source)):
        label = lambda name: value_label(part, source, values[name])  # noqa: E731
        if part == CONF_OSCILLATE:
            return f"↔️ {label('on')} · ⏸ {label('off')}"
        if part == CONF_DIRECTION:
            return f"↻ {label('on')} · ↺ {label('off')}"
        manual = values.get("manual")
        return f"🅰️ {label('auto')} · Ⓜ️ {label('manual') if manual is not None else 'a set speed'}"
    if page == 3 and (pair := two_state(part, source)):
        return f"{ICONS[part]} {' · '.join(label for _, label in pair)}"
    if part == CONF_SPEED:
        speed = _build_speed(source, fan_info(hass, source), number_info(hass, source), select_info(hass, source))
        levels = speed_levels(speed, mqtt_speed_range(hass, source)) if speed else []
        if not levels:
            return f"{icon('⏻')}On / off only"
        # The words the source names its speeds by (owner, 2026-11-04); a fan's own are numbered.
        words = [label for label, _ in levels]
        if not all(words):
            words = [str(number) for number in range(1, len(levels) + 1)]
        return icon("🎚️") + (f"{words[0]}–{words[-1]}" if len(words) > 6 else " · ".join(words))
    if part == CONF_OSCILLATE:
        domain = _build_oscillate(source, number_info(hass, source), select_info(hass, source)).domain
    elif part == CONF_DIRECTION:
        domain = _build_direction(source, False, select_info(hass, source)).domain
    else:
        domain = source.split(".", 1)[0]
    if domain == "fan" and part != CONF_MODE:
        return (f"{icon('↔️')}The fan's own" if part == CONF_OSCILLATE
                else f"{icon('↻')}Forward · {icon('↺')}Reverse")
    if domain in ("switch", "input_boolean") or (part == CONF_DIRECTION and domain != "select"):
        return {CONF_OSCILLATE: f"{icon('↔️')}On = oscillate · {icon('⏸')}Off",
                CONF_DIRECTION: f"{icon('↻')}On · {icon('↺')}Off",
                CONF_MODE: f"{icon('🅰️')}On = Auto · {icon('Ⓜ️')}Off = Manual"}[part]
    options = value_options(ctx, part, source)
    if page == 3 and options:
        return f"{ICONS[part]} {' · '.join(options)}"
    if options is None:
        info = number_info(hass, source)
        return f"{icon('⚠️')}{_trim(info.minimum)} to {_trim(info.maximum)}, step {_trim(info.step)}"
    noun = "preset" if part == CONF_MODE and domain == "fan" else "option"
    if not options:
        return f"{icon('⚠️')}No {noun}s"
    return f"{icon('⚠️')}{len(options)} {noun}{'s' if len(options) != 1 else ''}"


# --- a submitted page ---


def value_errors(ctx: Any, draft: dict[str, Any], parts: Any = VALUE_KEYS) -> dict[str, str]:
    """Each on part's pair (of ``parts``): both picked (a fan's Manual may stay empty), and different."""
    errors: dict[str, str] = {}
    for part, (first, second) in VALUE_KEYS.items():
        if part not in parts:
            continue
        source = part_source(draft, part)
        if not needs_values(ctx, part, source):
            continue
        values = draft["values"].get(part) or {}
        missing = {name: "add_pick_value" for name in (first, second) if values.get(name) is None
                   and not (name == second and manual_optional(part, source))}
        if not missing and values.get(first) == values.get(second):
            missing[second] = "add_same_value"
        errors.update({ctx.value_field(part, name): code for name, code in missing.items()})
    return errors


def validate(ctx: Any, page: str, draft: dict[str, Any],
             drawn: dict[str, str | None] | None = None) -> dict[str, str]:
    """The fan's own checks on the pairs: page 3's; on page 2 only the pairs drawn for the entity each part still holds. A part whose entity was changed on the page is not refused on that press.

    ``drawn`` is page 2's entities as ``apply`` read them before the submit changed the draft, so both judge "changed"
    alike even with no showing recorded; left out, they are read from the record (``drawn_sources``)."""
    if page != "parts":
        return value_errors(ctx, draft)
    drawn = drawn_sources(ctx, draft) if drawn is None else drawn
    return value_errors(ctx, draft, [part for part in VALUE_KEYS if (source := part_source(draft, part))
                                     and source == drawn[part] and picks_values(ctx, part, source)])


def apply(ctx: Any, page: str, draft: dict[str, Any], user_input: dict[str, Any]) -> dict[str, str]:
    """The submitted page into the draft; the fan's own errors.

    Page 2: the switches and each on part's entity, as before; then each on part's pair. A part still holding the entity
    the page was drawn with takes its two submitted values. A part whose entity changed takes the new entity's values as
    they open, and any value sent with it is ignored: it was the old entity's. A part switched off
    keeps its entity and values."""
    drawn = None
    if page == "parts":
        drawn = drawn_sources(ctx, draft)
        draft["options"] = {key: bool(user_input.get(key)) for key in SWITCHES}
        for part, switch in PARTS.items():
            if switch is None or draft["options"][switch]:  # a part switched off keeps its match
                draft["sources"][part] = user_input.get(ctx.source_field(part)) or None
        for part, source in on_parts(draft):
            if part not in VALUE_KEYS:
                continue
            if source != drawn[part]:
                if (pair := opening_values(ctx, part, source)) is not None:
                    draft["values"][part] = pair
            elif picks_values(ctx, part, source):
                draft["values"][part] = {"entity_id": source, **{
                    name: None if user_input.get(ctx.value_field(part, name)) in (None, "")
                    else user_input[ctx.value_field(part, name)] for name in VALUE_KEYS[part]}}
    else:
        for part, source in on_parts(draft):
            names = VALUE_KEYS[part] if needs_values(ctx, part, source) else ()
            if names:
                draft["values"][part] = {"entity_id": source, **{
                    name: None if user_input.get(ctx.value_field(part, name)) in (None, "")
                    else user_input[ctx.value_field(part, name)] for name in names}}
    return validate(ctx, page, draft, drawn)


def errors(ctx: Any, page: str, draft: dict[str, Any], code: str) -> dict[str, str]:
    """A model refusal: on page 2 at the part's picker it names, else at the top."""
    part = ERROR_PARTS.get(code) if page == "parts" else None
    return {ctx.source_field(part) if part else "base": code}


# --- the rows ---


def part_filters(part: str) -> list[EntityFilterSelectorConfig]:
    return [EntityFilterSelectorConfig(**spec) for spec in part_filter(part)]


def part_fields(ctx: Any, draft: dict[str, Any], part: str, switch: str | None,
                fields: dict[Any, Any], suggested: dict[str, Any]) -> None:
    """A part's picker (shown while its switch is on); the two value pickers of the entity the page is drawn with, shown
    while the picker holds it; then for each other entity known ahead whose values are not picked, its line,
    shown only while the picker holds that entity; and one line for any entity whose values the page did not draw."""
    picker = ctx.source_field(part)
    fields[ctx.visible_marker(picker, {"field": switch, "value": True}) if switch else vol.Optional(picker)] = (
        EntitySelector(EntitySelectorConfig(domain=list(ADD_DOMAINS[part]), filter=part_filters(part))))
    drawn = draft["sources"].get(part)
    if drawn:
        suggested[picker] = drawn
    if paired := picks_values(ctx, part, drawn):
        stored = draft["values"].get(part) or {}
        for name in VALUE_KEYS[part]:
            fields[ctx.visible_marker(ctx.value_field(part, name), {"field": picker, "value": drawn})] = (
                value_picker(ctx, part, drawn))
            if stored.get("entity_id") == drawn and stored.get(name) is not None:
                suggested[ctx.value_field(part, name)] = stored[name]
    slots = draft["slots"][part] = ctx.candidates(draft, part)
    known = []
    for index, source in enumerate(slots):
        if paired and source == drawn:
            known.append(source)
        elif not picks_values(ctx, part, source):
            known.append(source)
            fields[ctx.visible_marker(ctx.slot_field(part, "detail", index), {"field": picker, "value": source})] = (
                ctx.line(line(ctx, draft, part, source, 2)))
    if not ctx.modern:
        return
    if part == CONF_SPEED:
        fields[ctx.visible_marker(f"{part}_none", {"field": picker, "operator": "not_exists"})] = (
            ctx.line("No speed: on and off only."))
    fields[ctx.visible_marker(f"{part}_unread", [{"field": picker, "operator": "exists"},
                                                 {"field": picker, "operator": "not_in", "value": known}])] = (
        ctx.line("Next reads this entity."))


def rows(ctx: Any, page: str, draft: dict[str, Any]) -> tuple[dict[Any, Any], dict[str, Any]]:
    """The page's fields and suggested values."""
    fields: dict[Any, Any] = {}
    suggested: dict[str, Any] = {}
    if page == "parts":
        for part, switch in PARTS.items():
            if switch is None:
                part_fields(ctx, draft, part, None, fields, suggested)
        above: str | bool | None = True  # the switch of the group above, or True when that group is always open
        for key in SWITCHES:  # every part's switch
            if above:  # a grey rule closing the group above, then a blank line, so a switch sits with its own picker
                shown = None if above is True else {"field": above, "value": True}
                if ctx.modern:  # the 2026.11 frontend has the divider; an older one may not
                    rule = f"{key}_rule"
                    fields[ctx.visible_marker(rule, shown) if shown else vol.Optional(rule)] = ctx.Divider(
                        ConstantSelectorConfig(value=True))
                gap = f"{key}_gap"
                fields[ctx.visible_marker(gap, shown) if shown else vol.Optional(gap)] = ctx.line(" ")
            fields[vol.Optional(key, default=draft["options"][key])] = BooleanSelector()
            for part, switch in PARTS.items():
                if switch == key:
                    part_fields(ctx, draft, part, key, fields, suggested)
            above = key
        return fields, suggested
    from ...sources import _friendly_name

    for part, source in on_parts(draft):
        if fields and ctx.modern:  # a grey rule between parts, on the 2026.11 frontend
            fields[vol.Optional(f"{part}_rule")] = ctx.Divider(ConstantSelectorConfig(value=True))
        title = PART_TITLES[part] + (f" · {_friendly_name(ctx.hass, source)}" if source else "")
        fields[vol.Optional(f"{part}_title")] = ctx.line(title)
        fields[vol.Optional(f"{part}_line")] = ctx.line(line(ctx, draft, part, source, 3))
        if not needs_values(ctx, part, source):
            continue
        stored = draft["values"].get(part) or {}
        stored = stored if stored.get("entity_id") == source else default_values(part, source)
        for name in VALUE_KEYS[part]:
            fields[vol.Optional(ctx.value_field(part, name))] = value_picker(ctx, part, source)
            if stored.get(name) is not None:
                suggested[ctx.value_field(part, name)] = stored[name]
    return fields, suggested


def placeholders(ctx: Any, page: str, draft: dict[str, Any]) -> dict[str, str]:
    """The page's name and picture, drawn after ``rows``, as today. Page 2 as it first opens: every switch on, a ring on
    each not prefilled; every later showing: only the switches on, a ring on one still missing a value. The level
    any, as page 2 drew it. Page 2 also gives each picker's and value picker's help (``help_key``): ``NEW_LINE`` on each
    field ``new_fields`` finds, empty on every other. Page 3 as set."""
    if page == "parts":
        first = first_showing(draft, page)
        shown = [switch for switch in SWITCHES if first or draft["options"].get(switch)]
        picture = accessory(ctx, draft, shown, ring_set(ctx, draft, first), mapped=False)
        new = new_fields(ctx, draft)
        helps = {help_key(field): NEW_LINE if field in new else "" for field in help_fields(ctx)}
        return {"name": draft["name"], "picture": data_uri(picture), **helps}
    picture = accessory(ctx, draft, switched_on(draft), marked=False)
    return {"name": draft["name"], "picture": data_uri(picture)}
