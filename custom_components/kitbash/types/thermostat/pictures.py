"""The Thermostat type's pictures: page 1's tile, pages 2 and 3, and its part of the device picture.

Pure to import (``tiles.py`` draws); a number's range is read inside ``scale``. The device picture's mode is drawn
with ``random.choice`` here, where today's code draws it.
"""

from __future__ import annotations

import dataclasses
import random
from typing import Any

from ...const import CONF_COOLING, CONF_HEATING, CONF_SETPOINT, CONF_TEMPERATURE
from ...model import _trim
from ...tiles import (
    GAP,
    VIEW_BOX,
    VIEW_H,
    VIEW_W,
    Block,
    Thermostat,
    canvas,
    current_reading,
    data_uri,
    reading_colour,
    thermostat_block,
    thermostat_gear_page,
    thermostat_levels_svg,
    thermostat_opened,
    thermostat_status,
    thermostat_tile,
    thermostat_tile_svg,
)
from ..contract import switched_on
from .modes import MODE_WORDS
from .parts import (
    CLIMATE_FEATURES,
    CLIMATE_READINGS,
    HUMIDITY,
    HUMIDITY_TARGET,
    HVAC_MODE,
    MODE_KEYS,
    PARTS,
    mode_values,
)
from . import rules

# ``Thermostat.doing`` for each ``CurrentHeatingCoolingState`` code ``rules.doing`` gives (1 and 2).
DOING = {1: "heating", 2: "cooling"}
# A drawn mode's HomeKit code, for ``rules.doing``.
MODE_CODE = {"off": 0, **{word: code for code, word in MODE_WORDS.items()}}

CANONICAL_MODES = {"off": "off", "heat": "heat", "heating": "heat", "cool": "cool", "cooling": "cool",
                   "auto": "auto", "automatic": "auto", "heat_cool": "auto"}


def scale(ctx: Any, source: str | None) -> tuple[float | None, float | None, float | None]:
    """A target source's lowest, highest and step: a climate's min_temp, max_temp and target_temp_step, a number's
    range and step; 0.5 when it gives no step."""
    from ...sources import number_info

    if not source:
        return None, None, None
    if source.startswith("climate."):
        attrs = ctx.attrs(source)
        return ctx.num(attrs.get("min_temp")), ctx.num(attrs.get("max_temp")), ctx.num(attrs.get("target_temp_step")) or 0.5
    info = number_info(ctx.hass, source)
    return info.minimum, info.maximum, info.step or 0.5


def fahrenheit(ctx: Any, draft: dict[str, Any] | None) -> bool:
    """The Unit the gear page shows: the temperature source's, else Home Assistant's."""
    source = draft["sources"].get(CONF_TEMPERATURE) if draft else None
    unit = ctx.attrs(source).get("unit_of_measurement") if source and source.startswith("sensor.") else None
    return (unit or str(ctx.hass.config.units.temperature_unit)) == "°F"


def reading(ctx: Any, draft: dict[str, Any], part: str, shown: list[str]) -> float | None:
    """A part's value now, while the part is on (with ``shown`` switches on)."""
    switch = PARTS[part]
    source = draft["sources"].get(part) if switch is None or switch in shown else None
    if not source:
        return None
    attrs = ctx.attrs(source)
    if source.startswith("climate."):
        return ctx.num(attrs.get(CLIMATE_READINGS.get(part) or CLIMATE_FEATURES[part][2]))
    state = ctx.states.get(source)
    return ctx.num(state.state if state else None)


def _source_mode(values: dict[str, Any], raw: str) -> str | None:
    """The mode a source whose state is ``raw`` is in: the picked mode whose first pick is that state, else the state's
    own word (``CANONICAL_MODES``), else None."""
    return next((m for m in MODE_KEYS if values.get(m) is not None and str(values[m]).split("|", 1)[0] == raw),
                CANONICAL_MODES.get(raw.casefold()))


def level_shown(ctx: Any, draft: dict[str, Any]) -> tuple[int, int, bool] | None:
    """``Thermostat.levels`` while the Level knob's switch is on: the level its source is at now (level 1 when that
    is not one of its levels, unavailable included), the level count and whether Home Assistant's unit picks the °C
    recipe. None with no knob, or its switch off."""
    knob = draft.get("knob") or {}
    values = list(knob.get("values") or ())
    if not knob.get("on") or not values:
        return None
    eid = knob["entity_id"]
    if knob.get("kind") == "attribute":
        state = ctx.attrs(eid).get(knob.get("attribute"))
    else:
        found = ctx.states.get(eid)
        state = found.state if found else None
    if knob.get("kind", "number") == "number":
        value = ctx.num(state)
        index = next((i for i, level in enumerate(values) if value is not None and abs(float(level) - value) < 1e-6), 0)
    else:
        index = values.index(state) if state in values else 0
    return index, len(values), str(ctx.hass.config.units.temperature_unit) == "°C"


def view(ctx: Any, draft: dict[str, Any], shown: list[str], mode: str | None = None) -> Thermostat:
    """The thermostat as drawn with the switches in ``shown`` on: in the mode given, else the one its source is in
    (Heat when it can't be told). Its modes are those picked, a climate's too; before any is picked, the four (Auto
    only with the range, so page 2's picture draws a mode in its colour). Auto's handles only with the range on;
    Auto on one dial has none. Auto with the Level knob on is the knob's paired markers at its source's level
    (``level_shown``)."""
    read = lambda part: reading(ctx, draft, part, shown)  # noqa: E731
    low, high = read(CONF_HEATING), read(CONF_COOLING)
    # The range is there when both its parts are, whatever the climate reports now: a climate in Heat often
    # gives no low and high (owner, 2026-11-04).
    ranged = "auto_range" in shown and bool(draft["sources"].get(CONF_HEATING) and draft["sources"].get(CONF_COOLING))
    source = draft["sources"].get(HVAC_MODE)
    values = mode_values(draft)
    modes = ([m for m in MODE_KEYS if values.get(m) is not None] if values
             else [m for m in MODE_KEYS if m != "auto" or ranged])
    if mode is None and source:
        state = ctx.states.get(source)
        mode = _source_mode(values, str(state.state) if state else "")
    if mode not in modes or mode == "off":
        # Off is not drawn on the dial while another mode is listed; a device that lists only Off is drawn in Off
        mode = next((m for m in ("heat", "cool", "auto") if m in modes), "off" if "off" in modes else "heat")
    lo, hi, _ = scale(ctx, draft["sources"].get(CONF_SETPOINT))
    unit_f = fahrenheit(ctx, draft)
    span = (lo, hi) if lo is not None and hi is not None and hi > lo else ((50, 90) if unit_f else (10, 32))
    target = read(CONF_SETPOINT)
    if target is not None and lo is not None and hi is not None and not lo <= target <= hi:
        target = None  # outside its own range is unknown, as at runtime (recovery.readable; a fan's 0.0 while off)
    if not ranged:
        low = high = None
    elif low is None or high is None:  # drawn a few degrees either side of the target
        middle = target if target is not None else round(sum(span) / 2)  # a target of 0 is a target
        step = 4 if unit_f else 2
        low, high = max(span[0], middle - step), min(span[1], middle + step)
    now = read(CONF_TEMPERATURE)
    if not draft.get("climate") and not draft["sources"].get(CONF_TEMPERATURE):
        now = target  # no reading picked: the target is the reading, as at runtime
    return Thermostat(draft["name"], mode, now, target, low, high,
                      read(HUMIDITY), read(HUMIDITY_TARGET), span, tuple(modes), unit_f,
                      levels=level_shown(ctx, draft) if mode == "auto" else None)


def accessory(ctx: Any, draft: dict[str, Any], shown: list[str], marked: Any = True) -> str:
    """A thermostat, as the fan's: the tile opened with the mode button's menu open on the modes filled, and its gear
    page. ``marked`` is the set of parts to ring (``"mode"``, ``"target"``, ``"now"``; page 2's prefill computes it), ``True`` all three, ``False`` or empty none (page 3). The mode drawn is the one the source is in, else Heat."""
    drawn = view(ctx, draft, shown)
    return canvas(
        [
            (0, 0, VIEW_W, VIEW_H, VIEW_BOX, thermostat_opened(drawn, marked=marked, menu=True)),
            (VIEW_W + GAP, 0, VIEW_W, VIEW_H, VIEW_BOX, thermostat_gear_page(drawn, marked=marked)),
        ],
        VIEW_H,
    )


def levels_picture(ctx: Any, draft: dict[str, Any], shown: list[str]) -> str:
    """Page 3 with Auto as levels: the levels picture, as raw SVG."""
    return thermostat_levels_svg(view(ctx, draft, shown, "auto"), draft["inventory"]["levels"]["values"],
                                 fahrenheit(ctx, draft),
                                 celsius_recipe=str(ctx.hass.config.units.temperature_unit) == "°C")


def levels_help(ctx: Any, draft: dict[str, Any], shown: list[str]) -> str:
    """The levels picture as a field's help needs it: a markdown image holding its ``data:`` URI (the Level knob
    section's switch)."""
    return f"![Level knob]({data_uri(levels_picture(ctx, draft, shown))})"


def tile(ctx: Any, name: str) -> str:
    """Page 1's tile, named ``name``, heating, in Home Assistant's unit."""
    sample = (72, 70) if fahrenheit(ctx, None) else (22, 21)
    return thermostat_tile_svg(Thermostat(name, "heat", *sample))


def device_state(ctx: Any, draft: dict[str, Any]) -> Thermostat:
    """A thermostat on the device menu: in one of the modes it has, at random each time it is drawn, as a fan's
    slider level (owner, 2026-11-04). Its dial's ends are the range placed at Next when the draft has one; its
    ``doing`` is what the runtime would say it is doing in the state drawn."""
    drawn = view(ctx, draft, switched_on(draft))
    modes = [mode for mode in drawn.modes if mode != "off"] or ["heat"]
    state = view(ctx, draft, switched_on(draft), random.choice(modes))
    dial = (draft["values"].get("each_mode") or {}).get("dial") or {}
    # A dial of no width (a target whose lowest is its highest) keeps the view's span, as ``view`` does.
    if dial.get("low") is not None and dial.get("high") is not None and dial["high"] > dial["low"]:
        state = dataclasses.replace(state, scale=(dial["low"], dial["high"]))
    return dataclasses.replace(state, doing=_doing(ctx, draft, state))


def _doing(ctx: Any, draft: dict[str, Any], state: Thermostat) -> str | None:
    """``"heating"``, ``"cooling"`` or None at rest, by the runtime's own ``rules.doing`` over the drawn view:
    the climate's ``hvac_action`` only while the climate is in the mode drawn; the reading is the target when no
    temperature and no climate is picked."""
    if state.mode == "off":
        return None
    climate = draft.get("climate")
    native = ctx.states.get(climate) if climate else None
    action = None
    if native is not None and _source_mode(mode_values(draft), str(native.state)) == state.mode:
        action = ctx.attrs(climate).get("hvac_action")
    levels = ((draft["values"].get("each_mode") or {}).get("auto") or {}).get("target") == "levels"
    ranged = state.mode == "auto" and state.low is not None and state.high is not None
    low, high = (state.low, state.high) if ranged else (state.target, state.target)
    return DOING.get(rules.doing(MODE_CODE.get(state.mode, 0), action, levels,
                                 not draft["sources"].get(CONF_TEMPERATURE) and not climate, state.now, low, high))


def status(state: Thermostat) -> str:
    return thermostat_status(state)


# As a device's first accessory, its opened view's line lists readings in place of the count (iOS 27.2's Home, the
# Home app screenshots, 2026-11-14): its own, then each other accessory's ``line_part`` in the device's order.
LEADS_LINE = True


def line_part(state: Thermostat) -> str:
    """Its reading on that line: "Current 78°"."""
    return current_reading(state)


def device_tile(name: str, draft: dict[str, Any], state: Thermostat, status: str) -> str:
    """The device's tile: the thermostat's own; ``status`` is the count when the device holds several."""
    return thermostat_tile(Thermostat(name, state.mode, state.now, state.target, state.low, state.high,
                                      fahrenheit=state.fahrenheit, doing=state.doing, levels=state.levels), status=status)


def control(state: Thermostat) -> None:
    """A thermostat adds no control to a shared opened tile: it draws its own."""
    return None


def opened(name: str, draft: dict[str, Any], state: Thermostat, status: str) -> str:
    """The opened tile of a device holding this thermostat alone: its dial and the mode menu open on the modes
    picked."""
    return thermostat_opened(state, menu=True)


def block(draft: dict[str, Any], state: Thermostat) -> Block:
    """Its own block in a device's strip (it has no tall control)."""
    return thermostat_block(state)


def on(state: Thermostat) -> bool:
    """Whether the state drawn is on (the count line): any mode but Off."""
    return state.mode != "off"


def row(state: Thermostat) -> tuple[str, ...]:
    """The cells of its small-tile row after icon, label and status: the temperature now ("--" with none), then the
    reading's colour."""
    return (f"{'--' if state.now is None else _trim(state.now)}°", reading_colour(state))
