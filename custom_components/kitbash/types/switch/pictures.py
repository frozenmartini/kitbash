"""The Switch type's pictures: page 1's tile, pages 2 and 3, and its part of the device picture.

Pure (``tiles.py`` draws). Alone, a Switch opens to the on/off knob. In a device of several it is drawn by what the
device publishes it as (``types.published_kinds``; ``engine/pages.py`` gives the published kinds): published as an
Outlet, it is the Outlet's cell (a round button, named beside another Outlet); published as a Switch, a round button
when the device's primary is an Outlet, else a tall flip switch, its name under it only beside another Switch
(measured on an iPhone, 2026-11-15 and 2026-11-16). As the device's primary: the Switch's tile when published
as a Switch, the Outlet's (the power strip from three) when published as an Outlet.
"""

from __future__ import annotations

from typing import Any

from ...const import KIND_OUTLET, KIND_SWITCH
from ...tiles import ICON_SWITCH, Control, _tile
from ...tiles import opened as _opened
from ...tiles import tile_svg
from ..outlet.pictures import accessory as _accessory
from ..outlet.pictures import device_tile_in as _outlet_tile_in
from ..outlet.pictures import is_momentary
from ..outlet.pictures import strip as _outlet_strip


def accessory(draft: dict[str, Any], on: bool = True) -> str:
    """Page 2's picture of one switch: the opened Switch alone, centred, on or off as ``on`` says."""
    return _accessory(draft, ICON_SWITCH, on)


def tile(ctx: Any, name: str) -> str:
    """Page 1's tile, named ``name``, on."""
    return tile_svg(ICON_SWITCH, name, "On")


def device_state(ctx: Any, draft: dict[str, Any]) -> Control:
    """The Switch on; off when its entity (``draft["entity"]``, if any) is a momentary source, or when it is a preset
    switch (D13)."""
    return Control(ICON_SWITCH, not (is_momentary(draft.get("entity")) or draft.get("option") is not None))


def status(state: Control) -> str:
    return "On" if state.on else "Off"


def device_tile(name: str, draft: dict[str, Any], state: Control, status: str) -> str:
    return _tile(ICON_SWITCH, name, status)


def device_tile_in(name: str, draft: dict[str, Any], state: Control, status: str, kinds: tuple[str, ...]) -> str:
    """The tile of a device of several accessories whose primary is this Switch (``kinds``: as published): the
    Outlet's when it is published as an Outlet (the power strip from ``STRIP_MIN`` Outlets), else the Switch's."""
    if kinds[0] == KIND_OUTLET:
        return _outlet_tile_in(name, draft, state, status, kinds)
    return _tile(ICON_SWITCH, name, status)


def strip(draft: dict[str, Any], state: Control, kinds: tuple[str, ...]) -> Control:
    """Its cell in the strip, given the device's kinds as published: published as an Outlet (no Switch among them),
    the Outlet's cell; else a round button when the device's primary is an Outlet, else a tall flip switch, named as
    the accessory when the device publishes two or more Switches."""
    if KIND_SWITCH not in kinds:
        return _outlet_strip(draft, state, kinds)
    return Control(ICON_SWITCH, state.on, round=kinds[0] == KIND_OUTLET,
                   name=draft["name"] if kinds.count(KIND_SWITCH) >= 2 else "")


def opened(name: str, draft: dict[str, Any], state: Control, status: str) -> str:
    """The opened tile of a device holding this Switch alone: the on/off knob."""
    return _opened(name, status, [state])


def on(state: Control) -> bool:
    """Whether the state drawn is on (the count line)."""
    return state.on


def row(state: Control) -> tuple[str, ...]:
    """The cells of its small-tile row after icon, label and status: none."""
    return ()
