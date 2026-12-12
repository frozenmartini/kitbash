"""The Outlet type's pictures: page 1's tile, pages 2 and 3 (one Outlet opened, or the strip of several), and its
part of the device picture.

Pure (``tiles.py`` draws). Alone, an Outlet opens to the on/off knob, as a Light with no brightness does. In a device
of several it is drawn as the phone draws it (measured 2026-11-15): a round button
when the device's primary is an Outlet, else a tall flip switch; its name under it only when the device holds two or
more Outlets.
"""

from __future__ import annotations

from typing import Any

from ...const import KIND_OUTLET, MOMENTARY_DOMAINS
from ...tiles import (CANVAS_W, ICON_OUTLET, ICON_POWER_STRIP, STRIP_MIN, VIEW_BOX, VIEW_H, VIEW_W, Control, _tile,
                      canvas, count_line, outlet_count, strip_window)
from ...tiles import opened as _opened
from ...tiles import tile_svg


def is_momentary(entity: Any) -> bool:
    """Whether ``entity`` is a momentary source: its domain is one of ``MOMENTARY_DOMAINS`` (a button, an input button, a
    scene or a script). Drawn Off on pages 2 and 3 and the summary (owner, 2026-12-03, S12)."""
    return isinstance(entity, str) and entity.partition(".")[0] in MOMENTARY_DOMAINS


def accessory(draft: dict[str, Any], icon: str = ICON_OUTLET, on: bool = True) -> str:
    """Page 2's picture: the opened Outlet alone, centred, on or off as ``on`` says (``icon``, given: the Switch's,
    which shares the page); its status word follows ``on``."""
    body = _opened(draft["name"], "On" if on else "Off", [Control(icon, on)])
    return canvas([((CANVAS_W - VIEW_W) / 2, 0, VIEW_W, VIEW_H, VIEW_BOX, body)], VIEW_H)


def strip_picture(name: str, names: list[str], on: list[bool] | None = None) -> str:
    """Pages 2 and 3 with two or more outlets: the strip opened as the phone draws a device of Outlets with an Outlet
    primary, round buttons two to a row (one to a row for exactly three), each named, in the order given (the caller sorts them by name), under
    the page's name, centred. ``on`` is one flag per name, same order (all on when not given); the count line counts an
    off one off."""
    ons = [True] * len(names) if on is None else list(on)
    blocks = [Control(ICON_OUTLET, one_on, round=True, name=one) for one, one_on in zip(names, ons, strict=True)]
    window = strip_window(name, count_line(ons), blocks)
    return canvas([((CANVAS_W - VIEW_W) / 2, 0, VIEW_W, VIEW_H, VIEW_BOX, window)], VIEW_H)


def tile(ctx: Any, name: str) -> str:
    """Page 1's tile, named ``name``, on."""
    return tile_svg(ICON_OUTLET, name, "On")


def device_state(ctx: Any, draft: dict[str, Any]) -> Control:
    """The Outlet on; off when its entity (``draft["entity"]``, if any) is a momentary source."""
    return Control(ICON_OUTLET, not is_momentary(draft.get("entity")))


def status(state: Control) -> str:
    return "On" if state.on else "Off"


def device_tile(name: str, draft: dict[str, Any], state: Control, status: str) -> str:
    return _tile(ICON_OUTLET, name, status)


def device_tile_in(name: str, draft: dict[str, Any], state: Control, status: str, kinds: tuple[str, ...]) -> str:
    """The tile of a device of several accessories: the power-strip icon when the device's primary is an Outlet and it
    holds ``STRIP_MIN`` or more Outlets (owner, 2026-11-16, measured with an Outlet primary only: 3 Outlets alone and 4
    with a Thermostat), else the Outlet's own."""
    strip = kinds[0] == KIND_OUTLET and outlet_count(kinds) >= STRIP_MIN
    return _tile(ICON_POWER_STRIP if strip else ICON_OUTLET, name, status)


def strip(draft: dict[str, Any], state: Control, kinds: tuple[str, ...]) -> Control:
    """Its cell in the strip: a round button when the device's primary is an Outlet, else a tall flip switch; named as
    the accessory when the device holds two or more Outlets."""
    return Control(ICON_OUTLET, state.on, round=kinds[0] == KIND_OUTLET,
                   name=draft["name"] if kinds.count(KIND_OUTLET) >= 2 else "")


def opened(name: str, draft: dict[str, Any], state: Control, status: str) -> str:
    """The opened tile of a device holding this Outlet alone: the on/off knob."""
    return _opened(name, status, [state])


def on(state: Control) -> bool:
    """Whether the state drawn is on (the count line)."""
    return state.on


def row(state: Control) -> tuple[str, ...]:
    """The cells of its small-tile row after icon, label and status: none."""
    return ()
