"""The Fan type's pictures: page 1's tile, pages 2 and 3, and its part of the device picture.

Pure to import (``tiles.py`` draws); the speed read is imported inside ``levels``. A slider level is drawn with
``random.choice`` here, where today's code draws it.
"""

from __future__ import annotations

import random
from typing import Any

from ...const import CONF_SPEED, KIND_FAN, KIND_LIGHT
from ...model import ModelError, _build_speed, cleanup_name, speed_levels
from ...tiles import (
    GAP,
    ICON_CEILING_FAN,
    ICON_FAN,
    VIEW_BOX,
    VIEW_H,
    VIEW_W,
    Control,
    _tile,
    canvas,
    opened as _opened,
    settings_page,
    tile_svg,
)

# The sliders in the pictures of pages 2 and 3 and the device: a random level each time one is drawn.
PICTURE_LEVELS = range(10, 101, 10)
# What the still picture labels each switch's control with.
MARK_LABELS = {"oscillate": "Oscillate", "direction": "Direction"}


def has_speed(draft: dict[str, Any]) -> bool:
    """Whether the draft holds a Speed entity. Without one the Fan is an on / off switch in Home, and every picture
    draws it so: the flip switch, with no level."""
    return bool(draft["sources"].get(CONF_SPEED))


def tile(ctx: Any, name: str) -> str:
    """Page 1's tile, named ``name``, on."""
    return tile_svg(ICON_FAN, name, "On")


def levels(ctx: Any, draft: dict[str, Any]) -> list[int]:
    """The levels a fan's slider is drawn at: the speeds its speed entity maps to (25, 50, 75 and 100 for four,
    owner 2026-11-04); any level when it has none."""
    from ...sources import fan_info, mqtt_speed_range, number_info, select_info

    source = draft["sources"].get(CONF_SPEED)
    found: list[tuple[str, float]] = []
    if source:
        try:
            speed = _build_speed(source, fan_info(ctx.hass, source), number_info(ctx.hass, source),
                                 select_info(ctx.hass, source))
            found = speed_levels(speed, mqtt_speed_range(ctx.hass, source)) if speed else []
        except ModelError:
            found = []
    return sorted({round(pct) for _, pct in found}) or list(PICTURE_LEVELS)


def accessory(
    ctx: Any, draft: dict[str, Any], shown: list[str], marked: bool | set[str] = True, mapped: bool | None = None,
) -> str:
    """The fan with the switches in ``shown`` on: the tile opened and its gear page, side by side, no tile (owner,
    2026-11-02). ``marked`` is the set of switches to ring, each ring on its own (``"oscillate"``, ``"direction"``,
    ``"fan_mode"``); one not in ``shown`` is not drawn, so not ringed. ``True`` rings every drawn switch, ``False``
    or an empty set none. Speed is never ringed (owner, 2026-11-12). Named from page 1, on, the slider drawn
    afresh each time: at any level, or at one of the mapped speeds when ``mapped`` (owner, 2026-11-04); left out,
    ``mapped`` is "nothing was asked to be ringed", as page 3 drew it and page 2 did not. A draft with no Speed entity
    is an on / off switch: the control is the flip switch (no level), the opened line reads "On", the gear page reads
    "Powered On" and has no Fan Speed row, whatever ``mapped`` and ``marked`` say; no level is drawn."""
    name = draft["name"]
    options = dict.fromkeys(shown, True)
    ringed = set(options) if marked is True else set(marked or ()) & set(options)
    if mapped is None:
        mapped = not marked
    speed = has_speed(draft)
    level = random.choice(levels(ctx, draft) if mapped else PICTURE_LEVELS) if speed else None
    marks = {"direction": MARK_LABELS["direction"]} if "direction" in ringed else None
    items: list[tuple] = []
    # The gear page's order, as photographed: Fan Mode, Oscillate, Fan Speed. Fan Mode's
    # heading is left out: the flow calls it Manual / Auto (owner, 2026-11-04).
    if options.get("fan_mode"):
        items.append(("segments", "", ["Manual", "Auto"], "fan_mode" in ringed))
    if options.get("oscillate"):
        items.append(("toggle", MARK_LABELS["oscillate"], True, "oscillate" in ringed))
    if speed:
        items.append(("slider", "Fan Speed", level))
    return canvas(
        [
            (0, 0, VIEW_W, VIEW_H, VIEW_BOX, _opened(
                name, "On" if level is None else f"{level}%", [Control(ICON_FAN, True, level)],
                direction="direction" in options, marks=marks)),
            (VIEW_W + GAP, 0, VIEW_W, VIEW_H, VIEW_BOX, settings_page(
                ICON_FAN, name, "Powered On" if level is None else f"{level}% Speed", items)),
        ],
        VIEW_H,
    )


def device_state(ctx: Any, draft: dict[str, Any]) -> Control:
    """The fan on, its slider at one of its mapped speeds, at random each time it is drawn (owner, 2026-11-04), with
    its Direction button when the switch is on (drawn under its slider in a device of several). A draft with no Speed
    entity has no level: the on / off flip switch, still on and still carrying its Direction button."""
    level = random.choice(levels(ctx, draft)) if has_speed(draft) else None
    return Control(draft["kind"], True, level, direction=bool(draft["options"].get("direction", False)))


def published_name(name: str) -> str:
    """The name the Fan publishes (``build_assembled_fan``: letters, digits and a little punctuation), which the phone
    sorts the opened view by."""
    return cleanup_name(name)


def line_part(state: Control) -> str | None:
    """Its part of the opened line a Thermostat first in the device leads: "Speed 60%"; none without a speed (unmeasured)."""
    return None if state.level is None else f"Speed {state.level}%"


def status(state: Control) -> str:
    return "On" if state.level is None else f"{state.level}%"


def device_tile(name: str, draft: dict[str, Any], state: Control, status: str) -> str:
    return _tile(draft["kind"], name, status)


def device_tile_in(name: str, draft: dict[str, Any], state: Control, status: str, kinds: tuple[str, ...]) -> str:
    """The tile of a device of several accessories whose primary is this Fan (``kinds``: as published): the ceiling-fan
    icon when the device also holds a Light (the Home app draws a Fan with a Light so, and it cannot be changed; owner,
    2026-11-15), else the Fan's own."""
    both = KIND_FAN in kinds and KIND_LIGHT in kinds
    return _tile(ICON_CEILING_FAN if both else draft["kind"], name, status)


def control(state: Control) -> Control:
    """A fan adds its control to the device's opened tile."""
    return state


def opened(name: str, draft: dict[str, Any], state: Control, status: str) -> str:
    """The opened tile of a device holding this fan alone: its Direction button when the switch is on."""
    return _opened(name, status, [state], direction=draft["options"].get("direction", False))


def on(state: Control) -> bool:
    """Whether the state drawn is on (the count line)."""
    return state.on


def row(state: Control) -> tuple[str, ...]:
    """The cells of its small-tile row after icon, label and status: none."""
    return ()
