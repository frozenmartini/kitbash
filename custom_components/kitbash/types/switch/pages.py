"""The Switch type's Add-flow pages: the Outlet's pages 2 and 3, the strip's
one summary row (``group``), reopening (``reopen``), the first by name as primary (``accessories``), in the Switch's
words where they say outlet: "More switches", "Home app sorts switches by name.", "Turn on or pick at least one
switch."; a device pick finds its switches (``parts.is_switch``). The pictures of pages 2 and 3 are the Outlet's:
round buttons for two or more found, the on/off knob, with the Switch's icon, for one.

``found``: the draft keys of the device menu's "＋ Add switch from device" page (Plan D): what ``parts.suggest_switches``
found, all off, with each source's Off pick (the Outlet's pages draw the preset switches, ``types/outlet/pages.py``).
``history``: the Outlet's, the recorded histories the flow reads before page 2 (R18).
"""

from __future__ import annotations

from typing import Any

from ...tiles import ICON_SWITCH
from ..outlet.pages import PAGES, SLOTS, Words, accessories, errors, history, slots  # noqa: F401  (the Outlet's)
from ..outlet.pages import apply as _apply
from ..outlet.pages import group as _group
from ..outlet.pages import next as _next
from ..outlet.pages import ordered as _ordered
from ..outlet.pages import placeholders as _placeholders
from ..outlet.pages import reopen as _reopen
from ..outlet.pages import rows as _rows
from ..outlet.pages import seed_offs as _seed_offs
from ..outlet.pages import validate as _validate
from .parts import is_switch
from .presets import is_preset

SWITCH = Words(more="more_switches", line="switch_names_line", line_words="Home app sorts switches by name.",
               none="add_pick_switch", icon=ICON_SWITCH, fits=is_switch)


def next(page: str | None, draft: dict[str, Any]) -> str:  # noqa: A001 (the contract's name)
    """Page 3 after page 2 when it has a box, else the device."""
    return _next(page, draft)


def validate(ctx: Any, page: str, draft: dict[str, Any]) -> dict[str, str]:
    return _validate(ctx, page, draft, SWITCH)


def apply(ctx: Any, page: str, draft: dict[str, Any], user_input: dict[str, Any]) -> dict[str, str]:
    return _apply(ctx, page, draft, user_input, SWITCH)


def rows(ctx: Any, page: str, draft: dict[str, Any]) -> tuple[dict[Any, Any], dict[str, Any]]:
    return _rows(ctx, page, draft, SWITCH)


def placeholders(ctx: Any, page: str, draft: dict[str, Any]) -> dict[str, str]:
    return _placeholders(ctx, page, draft, SWITCH)


def group(ctx: Any, held: list[dict[str, Any]], name: str) -> dict[str, Any]:
    """A device's Switches, two or more, as one summary row, "Switch × N" (the engine's ``group`` hook): the Outlet's,
    the device's other switches listed off."""
    return _group(ctx, held, name, SWITCH)


def reopen(ctx: Any, acc: dict[str, Any]) -> dict[str, Any]:
    """A lone Switch's row (the engine's ``reopen`` hook): the Outlet's, the device's other switches listed off."""
    return _reopen(ctx, acc, SWITCH)


def found(ctx: Any, items: list[dict[str, Any]]) -> dict[str, Any]:
    """The "＋ Add switch from device" page's draft keys (D1; R5, R6, R7, B1): page 2's items, all off, in page 2's
    order (``ordered``: the climates, the fans, the dropdowns, then the single switches by name). Every option of a
    source is an item, none cut; at most ``SLOTS`` sources and ``SLOTS`` single switches are drawn, the rest wait for
    the next opening (D10 keeps the row), with no message. No "More switches" (``more`` stays empty); ``offs``, each
    source's Off pick, from the device's own switches of it."""
    items = _ordered(ctx, {}, [dict(item, on=False) for item in items])
    kept = list(dict.fromkeys(item["entity"] for item in items if is_preset(item)))[:SLOTS]
    presets = [item for item in items if is_preset(item) and item["entity"] in kept]
    plain = [item for item in items if not is_preset(item)][:SLOTS]
    keys = {"outlets": [*presets, *plain], "more": [], "names": {}, "found": True}
    _seed_offs(ctx, keys)
    return keys


