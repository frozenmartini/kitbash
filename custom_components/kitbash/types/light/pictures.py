"""The Light type's pictures: page 1's tile and its part of the device picture.

Pure (``tiles.py`` draws). The slider level is drawn with ``random.choice`` here, where today's code draws it.
"""

from __future__ import annotations

import random
from typing import Any

from ...const import KIND_FAN, KIND_LIGHT
from ...tiles import (
    CANVAS_W, DOTS, ICON_CEILING_FAN, ICON_LIGHT, VIEW_BOX, VIEW_H, VIEW_W, Control, _tile, canvas, opened as _opened,
    tile_svg,
)
from . import parts, rules

# The slider in the device picture: a random level each time one is drawn (``PICTURE_LEVELS``).
PICTURE_LEVELS = range(10, 101, 10)
# The parts each group of dots stands for (``tiles.DOTS`` has the groups in their drawing order).
DOT_PARTS = {"white": {"color_temperature"}, "colour": {"hue", "saturation"}}


def accessory(ctx: Any, draft: dict[str, Any], shown: set[str], marked: set[str]) -> str:
    """Page 2's picture: the opened Light alone, centred, no tile and no settings page. ``shown`` is
    the set of parts drawn (``brightness``, ``hue``, ``saturation``, ``color_temperature``), ``marked`` the set ringed;
    a part ringed is always drawn. Brightness is the slider at a level from ``PICTURE_LEVELS``, drawn afresh with
    ``random.choice``; without it the slider is the plain on / off one and the status "On". Hue and Saturation are the
    colour dots, one control with one ring labelled with what is ringed; Color temperature is the white dots."""
    drawn = set(shown) | set(marked)
    level = random.choice(PICTURE_LEVELS) if "brightness" in drawn else None
    marks = {"level": "Brightness"} if "brightness" in marked else {}
    dots = tuple(group for group in DOTS if drawn & DOT_PARTS[group])  # the same mapping as ``device_state``
    if "color_temperature" in marked:
        marks["white"] = "Color temp."
    ringed = [part.capitalize() for part in ("hue", "saturation") if part in marked]
    if ringed:
        marks["colour"] = " · ".join(ringed)
    body = _opened(
        draft["name"], "On" if level is None else f"{level}%", [Control(ICON_LIGHT, True, level)],
        marks=marks, dots=dots,
    )
    return canvas([((CANVAS_W - VIEW_W) / 2, 0, VIEW_W, VIEW_H, VIEW_BOX, body)], VIEW_H)


def tile(ctx: Any, name: str) -> str:
    """Page 1's tile, named ``name``, on."""
    return tile_svg(ICON_LIGHT, name, "On")


def shown_parts(ctx: Any, draft: dict[str, Any]) -> set[str]:
    """The parts this Light has, of ``brightness``, ``hue``, ``saturation`` and ``color_temperature``. A ``light``
    entity: what the entity says (brightness when it dims, the colour parts and the colour temperature by its colour
    modes); any other draft: the parts whose switch is on."""
    if parts.is_light(draft):
        from ...sources import light_info

        info = light_info(ctx.hass, draft.get("entity"))
        found = {"brightness": info.brightness, "hue": rules.has_color(info.modes),
                 "saturation": rules.has_color(info.modes), "color_temperature": rules.has_color_temp(info.modes)}
        return {part for part, has in found.items() if has}
    return {part for part in rules.PARTS if draft["options"].get(part)}


def device_state(ctx: Any, draft: dict[str, Any]) -> Control:
    """The light on: a slider at a random level when it dims, each time it is drawn (owner, 2026-11-04), and the dots of
    the colour parts it has (Color temperature the white ones, Hue or Saturation the colour ones) for its own opened
    view."""
    shown = shown_parts(ctx, draft)
    level = random.choice(PICTURE_LEVELS) if "brightness" in shown else None
    dots = tuple(group for group in DOTS if shown & DOT_PARTS[group])
    return Control(draft["kind"], True, level, dots)


def status(state: Control) -> str:
    return "On" if state.level is None else f"{state.level}%"


def device_tile(name: str, draft: dict[str, Any], state: Control, status: str) -> str:
    return _tile(draft["kind"], name, status)


def device_tile_in(name: str, draft: dict[str, Any], state: Control, status: str, kinds: tuple[str, ...]) -> str:
    """The tile of a device of several accessories whose primary is this Light (``kinds``: as published): the
    ceiling-fan icon when the device also holds a Fan (the Home app draws a Fan with a Light so, and it cannot be
    changed; owner, 2026-11-15), else the Light's own."""
    both = KIND_FAN in kinds and KIND_LIGHT in kinds
    return _tile(ICON_CEILING_FAN if both else draft["kind"], name, status)


def control(state: Control) -> Control:
    """A light adds its control to the device's opened tile."""
    return state


def opened(name: str, draft: dict[str, Any], state: Control, status: str) -> str:
    """The opened tile of a device holding this light alone."""
    return _opened(name, status, [state], direction=False, dots=state.dots)


def on(state: Control) -> bool:
    """Whether the state drawn is on (the count line)."""
    return state.on


def row(state: Control) -> tuple[str, ...]:
    """The cells of its small-tile row after icon, label and status: none."""
    return ()
