# Copyright (C) 2026 frozenmartini
# SPDX-License-Identifier: GPL-3.0-only
#
# Additional term under GPL-3.0 section 7(b): every picture drawn with this file carries the attribution comment
# ATTRIBUTION below. Copies and modified versions of this file must keep it, unchanged, in every picture they make.

"""Pure. Small SVG pictures of the Home app, for config-flow text.

A tile; the tile opened; an accessory's settings page (the gear); the thermostat's own three
(the tile, opened, its gear page); and ``canvas``,
which lays such zones out in one picture. The opened view and the settings page can
mark controls with a highlight ring and a label, to show where a switch puts them.

Imports neither Home Assistant nor pyhap. A picture travels as a
``data:image/svg+xml;base64,...`` URI in a description placeholder: HA's markdown
sanitizer allows ``data:image/`` sources in step descriptions and field help
text. The text inside the SVG carries the user's own names, so every string is
reduced to printable characters, shortened to fit the tile and XML-escaped.
Fonts come from the viewing device. Every picture is drawn light; ``data_uri`` gives it one style block that darkens
it while the page viewing it is dark (``DARK_SWAP``).
"""

from __future__ import annotations

from base64 import b64encode
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import math
import re
from xml.sax.saxutils import escape

from .const import KIND_OUTLET

ICON_FAN = "fan"
ICON_CEILING_FAN = "ceiling_fan"
ICON_LIGHT = "light"
ICON_THERMOSTAT = "thermostat"
ICON_OUTLET = "outlet"
ICON_POWER_STRIP = "power_strip"
ICON_SWITCH = "switch"
ICON_KITBASH = "kitbash"  # page 1's Kitbash tile only
# Shown size. 150 px fits two tiles side by side on a 360 px phone (owner, 2026-11-02).
TILE_PX = 150

_FONT = "-apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"
_NAME_CHARS = 16
_STATUS_CHARS = 18
# The opened view's line of a device of several, which can list readings ("Current 78° · Speed 60%"): as wide as the page.
_LINE_CHARS = 26


def fit(text: str, limit: int) -> str:
    """One line of printable text, cut to ``limit`` characters with an ellipsis."""
    text = " ".join("".join(ch if ch.isprintable() else " " for ch in str(text)).split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _text(value: str) -> str:
    return escape(value, {'"': "&quot;"})


def _fan(cx: int, cy: int, size: float, color: str) -> str:
    blades = "".join(
        f'<ellipse cx="{cx}" cy="{cy - 9 * size:g}" rx="{5 * size:g}" ry="{9 * size:g}" '
        f'fill="{color}" transform="rotate({angle} {cx} {cy})"/>'
        for angle in (0, 120, 240)
    )
    return blades + f'<circle cx="{cx}" cy="{cy}" r="{3 * size:g}" fill="#fff"/>'


def _ceiling_fan(cx: int, cy: int, size: float, color: str) -> str:
    """A ceiling fan as the Home app draws it: a canopy at the ceiling, a plain rod, four blades seen from a little
    below, and an oval centre drawn as the light, in the Light's colour with a white ring around it (the owner's pick,
    2026-11-16). Home draws a Fan with a Light so on the device's tile and fixes it."""
    s = size
    hub_y = cy + 3 * s
    canopy = (f'<path d="M{cx - 6 * s:g} {cy - 17 * s:g}H{cx + 6 * s:g}A{6 * s:g} {4.5 * s:g} 0 0 1 '
              f'{cx - 6 * s:g} {cy - 17 * s:g}z" fill="{color}"/>')
    rod = f'<rect x="{cx - 1.1 * s:g}" y="{cy - 13.5 * s:g}" width="{2.2 * s:g}" height="{14 * s:g}" fill="{color}"/>'
    blades = "".join(
        f'<line x1="{cx:g}" y1="{hub_y:g}" x2="{cx + dx * s:g}" y2="{hub_y + dy * s:g}" stroke="{color}" '
        f'stroke-width="{5.2 * s:g}" stroke-linecap="round"/>'
        for dx, dy in ((15, -6.5), (-15, -6.5), (12.5, 8), (-12.5, 8)))
    hub = (f'<ellipse cx="{cx:g}" cy="{hub_y:g}" rx="{7.4 * s:g}" ry="{5 * s:g}" fill="{_ICONS[ICON_LIGHT][1]}" '
           f'stroke="#fff" stroke-width="{1.6 * s:g}"/>')
    return canopy + rod + blades + hub


def _light(cx: int, cy: int, size: float, color: str) -> str:
    return (
        f'<circle cx="{cx}" cy="{cy - 3 * size:g}" r="{9 * size:g}" fill="{color}"/>'
        f'<rect x="{cx - 5 * size:g}" y="{cy + 6 * size:g}" width="{10 * size:g}" '
        f'height="{6 * size:g}" rx="{2 * size:g}" fill="#8e8e93"/>'
    )


def _outlet(cx: int, cy: int, size: float, color: str) -> str:
    """The Outlet's icon on a tile, a socket face: a rounded square with two slots and a ground hole, the holes dark, as
    the phone draws an Outlet's main tile (owner's screenshot, 2026-11-15 1:21 PM PST)."""
    hole = "#3d3200"  # every caller draws it in its colour; a control draws ``_power``, never the socket
    half = 11 * size
    return (
        f'<rect x="{cx - half:g}" y="{cy - half:g}" width="{2 * half:g}" height="{2 * half:g}" rx="{4.5 * size:g}" '
        f'fill="{color}"/>'
        f'<rect x="{cx - 5.6 * size:g}" y="{cy - 6 * size:g}" width="{2.4 * size:g}" height="{5.5 * size:g}" '
        f'rx="{1 * size:g}" fill="{hole}"/>'
        f'<rect x="{cx + 3.2 * size:g}" y="{cy - 6 * size:g}" width="{2.4 * size:g}" height="{5.5 * size:g}" '
        f'rx="{1 * size:g}" fill="{hole}"/>'
        f'<path d="M{cx - 1.8 * size:g} {cy + 6.4 * size:g}v{-1.6 * size:g}a{1.8 * size:g} {1.8 * size:g} 0 0 1 '
        f'{3.6 * size:g} 0v{1.6 * size:g}z" fill="{hole}"/>'
    )


def _power_strip(cx: float, cy: float, size: float, color: str) -> str:
    """The icon of a power strip as the Home app draws it (the owner's pick, 2026-11-16): a rounded bar with a rocker at
    its left end, three round sockets of two slots each, and its cord leaving at the right. Drawn on the summary
    picture only (the device tile and the small tile of three or more Outlets), never on page 1."""
    s = size
    face = "#fff8d9"  # the sockets' faces and the rocker, lighter than the bar
    left = cx - 18.5 * s
    parts = [f'<rect x="{left:g}" y="{cy - 6.5 * s:g}" width="{30 * s:g}" height="{13 * s:g}" rx="{3.4 * s:g}" '
             f'fill="{color}"/>',
             f'<rect x="{left + 2.4 * s:g}" y="{cy - 3 * s:g}" width="{1.7 * s:g}" height="{6 * s:g}" '
             f'rx="{0.8 * s:g}" fill="{face}"/>',
             f'<rect x="{left + 30 * s:g}" y="{cy - 1.4 * s:g}" width="{2.2 * s:g}" height="{2.8 * s:g}" fill="{color}"/>',
             f'<rect x="{left + 31 * s:g}" y="{cy - 0.7 * s:g}" width="{6 * s:g}" height="{1.4 * s:g}" '
             f'rx="{0.7 * s:g}" fill="{color}"/>']
    for step in (9.2, 17.2, 25.2):
        x = left + step * s
        parts.append(f'<circle cx="{x:g}" cy="{cy:g}" r="{3.5 * s:g}" fill="{face}"/>')
        for offset in (-1.9, 0.7):
            parts.append(f'<rect x="{x + offset * s:g}" y="{cy - 1.9 * s:g}" width="{1.2 * s:g}" height="{3.8 * s:g}" '
                         f'rx="{0.5 * s:g}" fill="{color}"/>')
    return "".join(parts)


def _switch(cx: float, cy: float, size: float, color: str) -> str:
    """The Switch's icon, on its tile and its controls alike: a rocker, a rounded body with its paddle cut out at the
    top, so the paddle shows what is behind it (the phone's Switch control, owner's screenshot of 2026-11-15; its tile
    is unmeasured)."""
    w, h, r = 14 * size, 22 * size, 3 * size
    x, y = cx - w / 2, cy - h / 2
    pw, ph = 9 * size, 6.5 * size
    return (
        f'<path fill-rule="evenodd" fill="{color}" d="M{x + r:g} {y:g}h{w - 2 * r:g}a{r:g} {r:g} 0 0 1 {r:g} {r:g}'
        f'v{h - 2 * r:g}a{r:g} {r:g} 0 0 1 {-r:g} {r:g}h{-(w - 2 * r):g}a{r:g} {r:g} 0 0 1 {-r:g} {-r:g}'
        f'v{-(h - 2 * r):g}a{r:g} {r:g} 0 0 1 {r:g} {-r:g}z'
        f'M{cx - pw / 2:g} {y + 2.5 * size:g}h{pw:g}v{ph:g}h{-pw:g}z"/>'
    )


def _power(cx: float, cy: float, size: float, color: str) -> str:
    """The Outlet's glyph on a control (its knob or round button), a power symbol: an open ring and a bar through its
    gap, as the phone draws an Outlet's control (owner's screenshots, 2026-11-15)."""
    r, w = 13 * size, 2.6 * size
    return (
        f'<path d="M{cx - r * 0.64:g} {cy - r * 0.77:g}A{r:g} {r:g} 0 1 0 {cx + r * 0.64:g} {cy - r * 0.77:g}" '
        f'fill="none" stroke="{color}" stroke-width="{w:g}" stroke-linecap="round"/>'
        f'<line x1="{cx:g}" y1="{cy - r * 1.15:g}" x2="{cx:g}" y2="{cy - r * 0.1:g}" stroke="{color}" '
        f'stroke-width="{w:g}" stroke-linecap="round"/>'
    )


# The brand icon, as vectors (``brand/icon.svg``, the drawing ``brand/icon.png`` is rendered from), so it stays sharp
# at any size. Read at import, which HA runs off the loop. Its colours are upper case, so no dark swap touches them.
_LOGO = (Path(__file__).parent / "brand" / "icon.svg").read_text(encoding="utf-8")


def _kitbash(cx: float, cy: float, size: float, color: str) -> str:
    """Kitbash's own icon on page 1's tile (owner, 2026-12-12): the whole logo, nested where a type's icon goes.
    ``color`` is unused: the logo carries its own."""
    w = 27 * size
    return _ROOT.sub(f'<svg x="{cx - w / 2:g}" y="{cy - w / 2:g}" width="{w:g}" height="{w:g}" viewBox="0 0 1024 1024">',
                     _LOGO.strip(), count=1)


_ICONS = {ICON_FAN: (_fan, "#0a84ff", "#e5f1ff"), ICON_CEILING_FAN: (_ceiling_fan, "#0a84ff", "#e5f1ff"),
          ICON_LIGHT: (_light, "#ffb300", "#fff4d6"), ICON_OUTLET: (_outlet, "#f0c419", "#fbf1c4"),
          ICON_POWER_STRIP: (_power_strip, "#f0c419", "#fbf1c4"), ICON_SWITCH: (_switch, "#f0c419", "#fbf1c4"),
          ICON_KITBASH: (_kitbash, "", "#fff4d6")}
# A type whose control (knob, slider, round button) carries another glyph and colour than its tile: the Outlet's power
# symbol.
_CONTROL_ICONS = {ICON_OUTLET: (_power, "#c9a400")}


def _control_draw(icon: str):
    """The glyph and its colour a control of ``icon`` draws: its own control glyph, else its tile icon."""
    return _CONTROL_ICONS[icon] if icon in _CONTROL_ICONS else _ICONS[icon][:2]


def _tile(icon: str, name: str, status: str, badge: str | None = None) -> str:
    """The inside of a tile, on a 180 x 180 grid."""
    draw, color, wash = _ICONS[icon]
    parts = [
        '<rect x="4" y="4" width="172" height="172" rx="24" fill="#fff" stroke="#d1d1d6" stroke-width="2" class="face"/>',
        f'<circle cx="46" cy="48" r="28" fill="{wash}"/>',
        draw(46, 48, 1.4, color),
    ]
    if badge is not None:
        badge_draw, badge_color, _ = _ICONS[badge]
        parts += [
            '<circle cx="72" cy="74" r="14" fill="#fff" stroke="#d1d1d6" stroke-width="1.5" class="face"/>',
            badge_draw(72, 74, 0.8, badge_color),
        ]
    parts += [
        _label(22, 128, 17, "#1c1c1e", fit(name, _NAME_CHARS), 'font-weight="600"'),
        _label(22, 154, 15, "#6e6e73", fit(status, _STATUS_CHARS)),
    ]
    return "".join(parts)


def tile_svg(icon: str, name: str, status: str, badge: str | None = None) -> str:
    """A tile drawn on a 180-unit grid and shown at TILE_PX: an icon, an optional smaller badge icon, the name and a status line."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{TILE_PX}" height="{TILE_PX}" viewBox="0 0 180 180">'
        + _tile(icon, name, status, badge)
        + "</svg>"
    )


def _label(x: float, y: float, size: int, fill: str, text: str, extra: str = "") -> str:
    return (
        f'<text x="{x:g}" y="{y:g}" font-family="{_FONT}" font-size="{size}" fill="{fill}" {extra}>'
        f"{_text(text)}</text>"
    )


# --- The tile opened and its settings page, drawn from the owner's iOS 27 screenshots ---
# (A window fan alone: the tall slider, the direction button, the gear; Ceiling Fan with its
# light: one tall control per accessory side by side, "All On"; a fan's gear page in the
# light theme: Fan Mode, Oscillate, Fan Speed, 2026-11-03). Both are drawn on a
# 180 x 330 grid and shown at VIEW_W x VIEW_H, a phone's proportions.

VIEW_W, VIEW_H = TILE_PX, 275
GAP = 10
# Two columns of 150 px, the grid a canvas is laid out on; it is shown as wide as the dialog.
CANVAS_W = 2 * TILE_PX + GAP
# An Outlet is yellow when on, as the phone draws it (2026-11-15); so is a Switch (2026-11-15, "2x switch").
_ACCENT = {ICON_FAN: "#6dcff6", ICON_LIGHT: "#ffd60a", ICON_OUTLET: "#f7d64a", ICON_SWITCH: "#f7d64a"}
# One slider size everywhere, alone or side by side, measured from the owner's iOS 27
# screenshots (2026-11-03): 28% of the screen wide, 2.8 times as tall as wide, 9% apart.
PILL_W, PILL_H, PILL_R, PILL_GAP, PILL_TOP = 50, 140, 16, 17, 100
# The highlight on a marked control: a colour neither accent uses.
MARK = "#ff375f"
# The page behind the tile opened and the gear page: the gear page's light grey.
PAGE, _GREY = "#f2f2f7", "#8e8e93"


def _ring(x: float, y: float, w: float, h: float, r: float) -> str:
    """A thin dashed highlight (owner, 2026-11-04: thinner)."""
    return (f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="none" '
            f'stroke="{MARK}" stroke-width="1.2" stroke-dasharray="3 2"/>')


@dataclass(frozen=True)
class Control:
    """One accessory as its opened control draws it: ``level`` 0-100 for a slider, None for on/off."""

    icon: str
    on: bool
    level: int | None = None
    dots: tuple[str, ...] = ()  # drawn by the caller in the accessory's own opened view, never by ``opened``
    direction: bool = False  # a fan's Direction button, drawn under its slider in the strip (``_strip``)
    round: bool = False  # in the strip only: a round on/off button as wide as a slider, in place of the tall knob
    name: str = ""  # in the strip only: drawn under the control


def _knob(x: float, top: float, w: float, h: float, r: float, control: Control) -> str:
    """An on / off control as Home draws it: a knob in the track, at the top and in the accessory's colour with
    the icon white while on; at the bottom, a shade darker than the track, the icon in its own colour while off."""
    inset, kh = w * 0.048, h * 0.466
    ky = top + inset if control.on else top + h - inset - kh
    fill = _ACCENT[control.icon] if control.on else "#d1d1d6"
    draw = _control_draw(control.icon)
    return (
        f'<rect x="{x:g}" y="{top:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="#e5e5ea"/>'
        f'<rect x="{x + inset:g}" y="{ky:g}" width="{w - 2 * inset:g}" height="{kh:g}" rx="{r - inset:g}" fill="{fill}"/>'
        + draw[0](x + w / 2, ky + kh / 2 + 2, w / 85, "#fff" if control.on else draw[1])
    )


def _pill(x: float, top: float, w: float, h: float, r: float, control: Control, clip: str) -> str:
    if control.level is None:
        return _knob(x, top, w, h, r, control)
    filled = max(control.level, 18) if control.on else 0
    fh = filled / 100 * h
    draw = _control_draw(control.icon)[0]
    return (
        f'<clipPath id="{clip}"><rect x="{x:g}" y="{top:g}" width="{w:g}" height="{h:g}" rx="{r:g}"/></clipPath>'
        f'<g clip-path="url(#{clip})"><rect x="{x:g}" y="{top:g}" width="{w:g}" height="{h:g}" fill="#e5e5ea"/>'
        + (f'<rect x="{x:g}" y="{top + h - fh:g}" width="{w:g}" height="{fh:g}" fill="{_ACCENT[control.icon]}"/>' if fh else "")
        + "</g>"
        + draw(x + w / 2, top + h - w * 0.35, w / 85, "#fff" if fh else "#8e8e93")
    )


# The Home app's gear, measured on the owner's iOS 27 screenshot (2026-11-19): a solid body, eight short tapered teeth
# (one straight up), the hole cut through. Its outline for ``r`` = 10, about the origin; ``_gear`` moves and scales it.
_GEAR_PATH = (
    "M-2.06 -5.49A0.38 0.38 0 0 0 -1.82 -5.76L-1.40 -7.45A0.53 0.53 0 0 1 -0.95 -7.85A7.90 7.90 0 0 1 "
    "0.95 -7.85A0.53 0.53 0 0 1 1.40 -7.45L1.82 -5.76A0.38 0.38 0 0 0 2.06 -5.49A5.87 5.87 0 0 1 2.43 "
    "-5.34A0.38 0.38 0 0 0 2.78 -5.36L4.27 -6.26A0.53 0.53 0 0 1 4.88 -6.22A7.90 7.90 0 0 1 6.22 "
    "-4.88A0.53 0.53 0 0 1 6.26 -4.27L5.36 -2.78A0.38 0.38 0 0 0 5.34 -2.43A5.87 5.87 0 0 1 5.49 "
    "-2.06A0.38 0.38 0 0 0 5.76 -1.82L7.45 -1.40A0.53 0.53 0 0 1 7.85 -0.95A7.90 7.90 0 0 1 7.85 "
    "0.95A0.53 0.53 0 0 1 7.45 1.40L5.76 1.82A0.38 0.38 0 0 0 5.49 2.06A5.87 5.87 0 0 1 5.34 "
    "2.43A0.38 0.38 0 0 0 5.36 2.78L6.26 4.27A0.53 0.53 0 0 1 6.22 4.88A7.90 7.90 0 0 1 4.88 "
    "6.22A0.53 0.53 0 0 1 4.27 6.26L2.78 5.36A0.38 0.38 0 0 0 2.43 5.34A5.87 5.87 0 0 1 2.06 "
    "5.49A0.38 0.38 0 0 0 1.82 5.76L1.40 7.45A0.53 0.53 0 0 1 0.95 7.85A7.90 7.90 0 0 1 -0.95 "
    "7.85A0.53 0.53 0 0 1 -1.40 7.45L-1.82 5.76A0.38 0.38 0 0 0 -2.06 5.49A5.87 5.87 0 0 1 -2.43 "
    "5.34A0.38 0.38 0 0 0 -2.78 5.36L-4.27 6.26A0.53 0.53 0 0 1 -4.88 6.22A7.90 7.90 0 0 1 -6.22 "
    "4.88A0.53 0.53 0 0 1 -6.26 4.27L-5.36 2.78A0.38 0.38 0 0 0 -5.34 2.43A5.87 5.87 0 0 1 -5.49 "
    "2.06A0.38 0.38 0 0 0 -5.76 1.82L-7.45 1.40A0.53 0.53 0 0 1 -7.85 0.95A7.90 7.90 0 0 1 -7.85 "
    "-0.95A0.53 0.53 0 0 1 -7.45 -1.40L-5.76 -1.82A0.38 0.38 0 0 0 -5.49 -2.06A5.87 5.87 0 0 1 -5.34 "
    "-2.43A0.38 0.38 0 0 0 -5.36 -2.78L-6.26 -4.27A0.53 0.53 0 0 1 -6.22 -4.88A7.90 7.90 0 0 1 -4.88 "
    "-6.22A0.53 0.53 0 0 1 -4.27 -6.26L-2.78 -5.36A0.38 0.38 0 0 0 -2.43 -5.34A5.87 5.87 0 0 1 -2.06 "
    "-5.49ZM2.67 0.00A2.67 2.67 0 1 0 -2.67 0.00A2.67 2.67 0 1 0 2.67 0.00Z"
)


def _gear(x: float, y: float, r: float, size: float = 16) -> str:
    """The gear button on the light page: a white button, the gear dark (owner, 2026-11-04: not inverted); ``size`` is the
    button's radius, ``r`` the gear's size (10 on a button of 16)."""
    return (
        f'<circle cx="{x:g}" cy="{y:g}" r="{size:g}" fill="#fff" stroke="#d1d1d6" stroke-width=".8" class="face"/>'
        f'<path transform="translate({x:g} {y:g}) scale({r / 10:g})" fill="#3a3a3c" fill-rule="evenodd" d="{_GEAR_PATH}"/>'
    )


# The Direction button's centre below its slider's bottom, and its radius (the one fan alone: slider 100-240, 277).
DIRECTION_BELOW, DIRECTION_R = 37, 17


# The Home app's Direction arrow, fitted to a screenshot of the real button (owner, 2026-11-19; 92.8% pixel overlap): a thin
# circular arrow, its arc low in the disc and open at the top right, ending in an open chevron. Measures are fractions of
# the disc's radius; angles run clockwise from 3 o'clock.
_DIR_ARC = (-0.0039, 0.0902, 0.3637)  # the arc's centre offset (x, y) and radius
_DIR_STROKE = 0.0717
_DIR_HEAD = -64.75  # where the arc ends, degrees (it starts at 0 and runs clockwise to here: 295 degrees)
_DIR_ARROW = (3.75, 0.2443, 48.66)  # the chevron's axis (degrees below horizontal), arm length and half-opening


def _direction_arrow(cx: float, cy: float, r: float) -> str:
    """The white arrow of a Direction button of radius ``r`` centred on ``cx``, ``cy``."""
    gx, gy, radius = cx + _DIR_ARC[0] * r, cy + _DIR_ARC[1] * r, _DIR_ARC[2] * r
    head = math.radians(_DIR_HEAD)
    hx, hy = gx + radius * math.cos(head), gy + radius * math.sin(head)
    axis, arm, half = _DIR_ARROW
    ends = [(hx + arm * r * math.cos(math.radians(axis + 180 + sign * half)),
             hy + arm * r * math.sin(math.radians(axis + 180 + sign * half))) for sign in (1, -1)]
    path = (f"M{gx + radius:.2f} {gy:.2f}A{radius:.2f} {radius:.2f} 0 1 1 {hx:.2f} {hy:.2f}"
            f"M{ends[0][0]:.2f} {ends[0][1]:.2f}L{hx:.2f} {hy:.2f}L{ends[1][0]:.2f} {ends[1][1]:.2f}")
    return (f'<path d="{path}" stroke="#fff" stroke-width="{_DIR_STROKE * r:.2f}" fill="none" stroke-linecap="round" '
            f'stroke-linejoin="round"/>')


def _direction_button(cx: float, cy: float = 277) -> str:
    """Filled in the fan's colour, the Home app's white circle arrow (open at the top right) on it."""
    return (f'<circle cx="{cx:g}" cy="{cy:g}" r="{DIRECTION_R}" fill="{_ACCENT[ICON_FAN]}"/>'
            + _direction_arrow(cx, cy, DIRECTION_R))


# The dots under the slider of an opened Light: three whites and three colours, each group one
# control with one ring. ``DOTS`` is ``group: (first dot's x, the dots' fills)``.
DOTS = {
    "white": (30, ("#ffd9a8", "#fff1df", "#eaf2ff")),
    "colour": (110, ("#ff453a", "#32d74b", "#0a84ff")),
}


def _dots(group: str, label: str | None) -> str:
    """One group's three dots at y 262, and, with a ``label``, its ring and the label under it."""
    x0, fills = DOTS[group]
    out = "".join(
        f'<circle cx="{x0 + 20 * i}" cy="262" r="8" fill="{fill}" stroke="#c7c7cc" stroke-width=".6"/>'
        for i, fill in enumerate(fills)
    )
    if label is not None:
        out += _ring(x0 - 12, 250, 64, 24, 12)
        out += _label(x0 + 20, 285, 9, MARK, label, 'text-anchor="middle" font-weight="600"')
    return out


def opened(
    name: str, status: str, controls: list[Control], direction: bool = False,
    marks: dict[str, str] | None = None, dots: tuple[str, ...] = (),
) -> str:
    """The inside of the tile opened: the name, a status line, one tall control per accessory and the gear.

    With one fan, the direction button goes under the slider; it is the only button there
    (oscillate is on the gear page). ``marks`` highlights a control and labels it: keys
    ``"level"`` (the one slider) and ``"direction"`` (the button), each to its label.
    ``dots`` names the groups drawn under the slider, ``"white"`` and ``"colour"`` (none by default); ``marks`` rings
    and labels a group drawn, under its name.
    """
    marks = marks or {}
    parts = [
        # The Home app draws this over the owner's wallpaper; here, the gear page's light grey (owner, 2026-11-04).
        f'<rect x="2" y="2" width="176" height="326" rx="26" fill="{PAGE}"/>',
        _label(90, 44, 19, "#000", fit(name, 15), 'text-anchor="middle" font-weight="500"'),
        _label(90, 66, 13, _GREY, fit(status, _STATUS_CHARS), 'text-anchor="middle"'),
    ]
    if len(controls) == 1:
        x = 90 - PILL_W / 2
        parts.append(_pill(x, PILL_TOP, PILL_W, PILL_H, PILL_R, controls[0], "k0"))
        if "level" in marks:
            parts += [_ring(x - 5, PILL_TOP - 5, PILL_W + 10, PILL_H + 10, PILL_R + 5),
                      _label(x + PILL_W + 7, PILL_TOP + PILL_H / 2 + 3, 9, MARK, fit(marks["level"], 10), 'font-weight="600"')]
        if direction:
            parts.append(_direction_button(90))
            if "direction" in marks:
                parts += [_ring(69, 256, 42, 42, 21),
                          _label(90, 317, 9, MARK, fit(marks["direction"], 10), 'text-anchor="middle" font-weight="600"')]
    else:  # side by side at the one size; past four, three to a row, shorter (a guess: only two have been seen)
        count = len(controls)
        per_row = min(count, 3 if count > 4 else count)
        rows = -(-count // per_row)
        gap = PILL_GAP if per_row <= 2 else 8
        h = PILL_H if rows == 1 else (180 - 12 * (rows - 1)) / rows  # clear of the gear
        for index, control in enumerate(controls):
            row, col = divmod(index, per_row)
            in_row = min(per_row, count - row * per_row)
            x = 90 - (in_row * PILL_W + (in_row - 1) * gap) / 2 + col * (PILL_W + gap)
            parts.append(_pill(x, PILL_TOP + row * (h + 12), PILL_W, h, PILL_R, control, f"k{index}"))
    parts.append(_gear(152, 302, 10))
    parts += [_dots(group, marks.get(group)) for group in DOTS if group in dots]
    return "".join(parts)


def _switch(x: float, y: float, on: bool) -> str:
    return (f'<rect x="{x:g}" y="{y:g}" width="24" height="14" rx="7" fill="{"#34c759" if on else "#e5e5ea"}"/>'
            f'<circle cx="{x + (17 if on else 7):g}" cy="{y + 7:g}" r="5.6" fill="#fff"/>')


def settings_page(icon: str, name: str, subtitle: str, items: list[tuple]) -> str:
    """The inside of one accessory's settings page (the gear), light theme as photographed.

    ``items`` are ``("segments", label, [choices])``, ``("toggle", label, on)`` or
    ``("slider", label, level)``, drawn between the accessory's own row and the Home
    app's rows (Room, Add to Home View, Favorites, Group). A segments or slider item has
    its label above its card; a toggle has it inside. A fourth element ``True``
    highlights the item: a ring, and its label in the mark colour.
    """
    draw, color, _ = _ICONS[icon]
    parts = [
        '<clipPath id="gc"><rect x="2" y="2" width="176" height="326" rx="22"/></clipPath><g clip-path="url(#gc)">',
        f'<rect x="2" y="2" width="176" height="326" fill="{PAGE}"/>',
        '<rect x="2" y="2" width="176" height="52" fill="#fafafc"/>',
        draw(22, 30, 0.65, color),
        _label(38, 26, 13, "#000", fit(name, 14), 'font-weight="600"'),
        _label(38, 42, 11, "#8e8e93", fit(subtitle, 22)),
        '<circle cx="160" cy="24" r="11" fill="#fff" stroke="#d1d1d6" stroke-width=".8" class="face"/>'
        '<path d="M155.5 19.5l9 9M164.5 19.5l-9 9" stroke="#000" stroke-width="1.6"/>',
        '<rect x="2" y="54" width="176" height=".8" fill="#d1d1d6"/>',
        # The accessory itself: its icon in an orange-edged square, its name, a remove button.
        '<rect x="10" y="62" width="160" height="32" rx="12" fill="#fff" class="face"/>',
        '<rect x="15" y="66" width="24" height="24" rx="7" fill="#fff" stroke="#ff9f0a" stroke-width="1.4" class="face"/>',
        draw(27, 79, 0.5, color),
        _label(46, 82, 11, "#000", fit(name, 16), 'font-weight="600"'),
        '<circle cx="158" cy="78" r="6" fill="#c7c7cc"/><path d="M155.6 75.6l4.8 4.8M160.4 75.6l-4.8 4.8" stroke="#fff" stroke-width="1.3"/>',
    ]
    y = 102
    for kind, label, value, *marked in items:
        mark = any(marked)
        tint = MARK if mark else "#8e8e93"
        if kind == "toggle":
            if mark:
                parts.append(_ring(6, y - 3, 168, 32, 13))
            parts += [f'<rect x="10" y="{y}" width="160" height="26" rx="10" fill="#fff" class="face"/>',
                      _label(18, y + 17, 11, MARK if mark else "#000", label, 'font-weight="600"' if mark else ""),
                      _switch(138, y + 6, bool(value))]
            y += 36
            continue
        if label:  # a segments item may go without its heading
            parts.append(_label(14, y + 9, 11, tint, label, 'font-weight="600"'))
        y += 15
        if mark:
            parts.append(_ring(6, y - 3, 168, 34, 13))
        parts.append(f'<rect x="10" y="{y}" width="160" height="28" rx="10" fill="#fff" class="face"/>')
        if kind == "segments":
            w = 150 / len(value)
            parts.append(f'<rect x="15" y="{y + 4}" width="150" height="20" rx="10" fill="#eeeef0"/>'
                         f'<rect x="15.5" y="{y + 4.5}" width="{w:g}" height="19" rx="9.5" fill="#fff" '
                         f'stroke="#e5e5ea" stroke-width=".8" class="pick"/>')
            parts += [
                _label(15 + w * i + w / 2, y + 18, 9, "#000", choice, 'text-anchor="middle"')
                for i, choice in enumerate(value)
            ]
        else:
            lv = value / 100 * 140
            parts.append(
                f'<rect x="20" y="{y + 12.5}" width="140" height="3" rx="1.5" fill="#e5e5ea"/>'
                f'<rect x="20" y="{y + 12.5}" width="{lv:g}" height="3" rx="1.5" fill="#ff9f0a"/>'
                f'<rect x="{12 + lv:g}" y="{y + 7}" width="16" height="14" rx="7" fill="#fff" '
                f'stroke="#e5e5ea" stroke-width=".8"/>'
            )
        y += 38
    rows = (("Room", None), ("Add to Home View", True), ("Include in Favorites", False))
    parts.append(f'<rect x="10" y="{y}" width="160" height="{len(rows) * 26}" rx="10" fill="#fff" class="face"/>')
    for index, (label, switch) in enumerate(rows):
        ry = y + index * 26
        if index:
            parts.append(f'<rect x="18" y="{ry}" width="152" height=".6" fill="#d1d1d6"/>')
        parts.append(_label(18, ry + 17, 10, "#000", label))
        if switch is None:
            parts.append(_label(162, ry + 17, 10, "#ff9f0a", "Choose…", 'text-anchor="end"'))
        else:
            parts.append(_switch(138, ry + 6, switch))
    y += len(rows) * 26 + 18
    if y < 316:  # past that, the page's end cuts it to a sliver
        parts += [
            _label(14, y, 11, "#8e8e93", "Group", 'font-weight="600"'),
            f'<rect x="10" y="{y + 8}" width="160" height="26" rx="10" fill="#fff" class="face"/>',
            _label(18, y + 25, 10, "#ff9f0a", "Group with Other Accessories…"),
        ]
    parts.append("</g>")
    return "".join(parts)


SMALL_H, SMALL_GAP = 52, 10  # a small tile on the 150-wide grid, as the Home app draws Lights / Off


def small_tiles_height(count: int) -> int:
    return count * SMALL_H + (count - 1) * SMALL_GAP


# Outlets in a device from which the Home app draws them as a power strip (owner, 2026-11-16: "starts when 3+ outlets"):
# one small tile, the strip's icon on the main tile, one round button a row when three are opened.
STRIP_MIN = 3


def outlet_count(kinds) -> int:
    """How many Outlets a device holds, as it publishes them: one per kind ``outlet`` in ``kinds``, the accessories'
    kinds in the device's order. The one place the count is made (the power-strip tile and icon read it): a device
    that publishes another kind as an Outlet gives its published kinds here."""
    return sum(1 for kind in kinds if kind == KIND_OUTLET)


def group_small_rows(rows: list[tuple], kinds, ons, labels) -> list[tuple]:
    """``rows`` (one ``small_tiles`` row per accessory, in ``kinds``' order) with the device's Outlets as one row, at the
    first Outlet's place, when it holds ``STRIP_MIN`` or more: the power-strip icon, "<the Outlets' label> × N", and the
    count line of the Outlets' ``ons`` (a flag per accessory, same order). ``labels`` are the types' labels, one per
    row, as the device publishes them: a row's own title is the accessory's name, which the grouped tile never takes.
    Fewer: ``rows`` as given. ``kinds`` are the kinds as the device publishes them, and so are the rows and the labels
    (a Switch published as an Outlet is an Outlet's row)."""
    if outlet_count(kinds) < STRIP_MIN:
        return list(rows)
    where = [index for index, kind in enumerate(kinds) if kind == KIND_OUTLET]
    out = list(rows)
    out[where[0]] = (ICON_POWER_STRIP, f"{labels[where[0]]} × {len(where)}", count_line(ons[index] for index in where))
    return [row for index, row in enumerate(out) if index not in where[1:]]


def small_tiles(rows: list[tuple]) -> str:
    """What a device holds, as the Home app's small tiles of ``(icon, name, status)`` stacked on a
    150-wide grid (owner's Home screenshot, 2026-11-04). A thermostat's icon is its reading,
    ``(ICON_THERMOSTAT, name, status, "72°")``, as the screenshot's Heater / Off; a fifth cell is the reading's
    colour (``reading_colour``), dark without it."""
    parts = []
    for index, (icon, name, status, *reading) in enumerate(rows):
        top = index * (SMALL_H + SMALL_GAP)
        middle = top + SMALL_H / 2
        parts.append(f'<rect x="1" y="{top + 1}" width="148" height="{SMALL_H - 2}" rx="14" fill="#fff" '
                     'stroke="#d1d1d6" stroke-width="1.5" class="face"/>')
        if icon == ICON_THERMOSTAT:
            parts.append(_label(8, middle + 6, 16, reading[1] if len(reading) > 1 else _AT_REST,
                                fit(reading[0] if reading else "--°", 4), 'font-weight="600"'))
        else:
            draw, color, wash = _ICONS[icon]
            parts += [f'<circle cx="25" cy="{middle:g}" r="15" fill="{wash}"/>', draw(25, round(middle), 0.75, color)]
        parts += [_label(48, top + 23, 13, "#1c1c1e", fit(name, 12), 'font-weight="600"'),
                  _label(48, top + 40, 12, "#6e6e73", fit(status, 13))]
    return "".join(parts)


# --- The thermostat, from the owner's Home screenshots of 2026-11-04 ---
# The tile: the reading where the icon goes, the name, the mode's line ("Heat to 67°", "Cool to 82°",
# "74°–78°" in Auto). Opened (921 x 2000 scaled by 0.19 onto the 180 x 330 grid): the name and
# "Current 74° · Humidity 59%", a 270° dial over the source's range with the reading as a dot, the
# gradient along the coloured part (from the cold end to the handle in Heat or Cool, between the
# handles in Auto), "KEEP BETWEEN" / "HEAT TO" / "COOL TO", the mode button and the gear; its menu
# lists Off, Cool, Heat, Auto. The gear page: one Thermostat service, no linked service: Hardware
# Display › Unit, Desired Humidity and Currently, Room. Off is not drawn (owner: not needed).

THERMO_MODES = (("off", "Off"), ("heat", "Heat"), ("cool", "Cool"), ("auto", "Auto"))
_MENU_ORDER = ("off", "cool", "heat", "auto")  # the Home app's
_CX, _CY, _R, _W = 90, 138.7, 64.2, 14.4
_LOW_RING, _HIGH_RING, _TRACK = "#7b9fdf", "#e58a5c", "#dcdce1"
_WARM = ((0, "#2f7bf5"), (.25, "#62aeea"), (.45, "#bfe2e2"), (.55, "#dcebd2"), (.68, "#efe2ae"),
         (.85, "#f2a46c"), (1, "#ec6a52"))
_COLD = ((0, "#2f7bf5"), (.3, "#62aeea"), (.55, "#bfe2e2"), (.75, "#d8ead6"), (1, "#8aa6de"))


@dataclass(frozen=True)
class Thermostat:
    """One thermostat as drawn: readings and targets in the source's unit (None when it has none),
    the dial's ends, the mode shown and the modes its menu lists."""

    name: str
    mode: str = "heat"
    now: float | None = None
    target: float | None = None
    low: float | None = None
    high: float | None = None
    humidity: float | None = None
    humidity_target: float | None = None
    scale: tuple[float, float] = (50, 90)
    modes: tuple[str, ...] = ("off", "heat", "cool")
    fahrenheit: bool = True
    doing: str | None = None  # "heating", "cooling" or None at rest: the type works it out for the state drawn
    # Auto as the Level knob: (the level shown, from 0; the level count; the °C recipe), else None. Drawn in Auto only,
    # as the paired markers on the levels' own dial (``_level_dial``), in place of the scale and the range.
    levels: tuple[int, int, bool] | None = None


def _deg(value: float | None) -> str:
    return "--" if value is None else f"{value:g}"


def current_reading(view: Thermostat) -> str:
    """A Thermostat's reading as Home words it under an opened name: "Current 78°"."""
    return f"Current {_deg(view.now)}°"


def thermostat_status(view: Thermostat, gear: bool = False) -> str:
    """The tile's line; the gear page's says Auto as "Heat to 67° - Cool to 82°" (photographed).
    Auto on one dial (no range) reads "Auto to 75°": the tile's real words there are unmeasured, drawn as Heat's, with Auto."""
    if view.mode == "auto" and view.levels:
        _, _, low, high = _level_pair(*_level_at(view))
        return f"Heat to {low}° - Cool to {high}°" if gear else f"{low}°–{high}°"
    if view.mode == "auto" and view.low is None:
        return "Auto" if view.target is None else f"Auto to {_deg(view.target)}°"
    if view.mode == "auto":
        return (f"Heat to {_deg(view.low)}° - Cool to {_deg(view.high)}°" if gear
                else f"{_deg(view.low)}°–{_deg(view.high)}°")
    if view.mode == "off":
        return "Off"
    word = dict(THERMO_MODES)[view.mode]
    return word if view.target is None else f"{word} to {_deg(view.target)}°"


HEATING, COOLING, _AT_REST = "#f09242", "#56bde4", "#1c1c1e"


def reading_colour(view: Thermostat) -> str:
    """The reading's colour: orange while the Thermostat is heating, blue while it is cooling, else dark."""
    return HEATING if view.doing == "heating" else COOLING if view.doing == "cooling" else _AT_REST


def thermostat_tile(view: Thermostat, status: str | None = None) -> str:
    """The thermostat's tile on the 180 grid: the reading where the icon goes, large, in ``reading_colour``. The line
    under the name is ``status`` when given (a device of several: its count), else the mode's own."""
    line = thermostat_status(view) if status is None else status
    return ('<rect x="4" y="4" width="172" height="172" rx="24" fill="#fff" stroke="#d1d1d6" stroke-width="2" class="face"/>'
            + _label(20, 70, 46, reading_colour(view), f"{_deg(view.now)}°", 'font-weight="600"')
            + _label(22, 128, 17, "#1c1c1e", fit(view.name, 14), 'font-weight="600"')
            + _label(22, 154, 15, "#6e6e73", fit(line, _STATUS_CHARS)))


def thermostat_tile_svg(view: Thermostat) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{TILE_PX}" height="{TILE_PX}" viewBox="0 0 180 180">'
            + thermostat_tile(view) + "</svg>")


def _colour(stops, at: float) -> str:
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        if at <= p1:
            f = (at - p0) / (p1 - p0)
            mix = [round(int(c0[i:i + 2], 16) * (1 - f) + int(c1[i:i + 2], 16) * f) for i in (1, 3, 5)]
            return "#" + "".join(f"{v:02x}" for v in mix)
    return stops[-1][1]


def _point(angle: float) -> tuple[float, float]:
    return _CX + _R * math.sin(math.radians(angle)), _CY - _R * math.cos(math.radians(angle))


def _arc(a0: float, a1: float, colour: str, cap: str = "butt") -> str:
    (x0, y0), (x1, y1) = _point(a0), _point(a1)
    return (f'<path d="M{x0:.2f} {y0:.2f}A{_R} {_R} 0 {int(a1 - a0 > 180)} 1 {x1:.2f} {y1:.2f}" fill="none" '
            f'stroke="{colour}" stroke-width="{_W}" stroke-linecap="{cap}"/>')


def _band(a0: float, a1: float, stops, span: float = 1.0) -> str:
    """The coloured part of the dial: the gradient runs along the band, not the scale. A piece every half degree, so the
    colour change shows no stripes (3 degrees did, owner 2026-11-19)."""
    steps = max(2, int((a1 - a0) / 0.5))
    out = [_arc(a0, a0 + 0.1, stops[0][1], "round")]
    for i in range(steps):
        s0 = a0 + (a1 - a0) * i / steps
        out.append(_arc(s0, min(a1, a0 + (a1 - a0) * (i + 1) / steps + 0.3), _colour(stops, span * (i + .5) / steps)))
    return "".join(out)


def _handle(angle: float, ring: str) -> str:
    x, y = _point(angle)
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="6.1" fill="#fff" stroke="{ring}" stroke-width="1.1"/>'


RING_PARTS = ("mode", "target", "now")
# The Mode ring's menu: the box's bottom edge (the button's), a row's height and the box's padding.
_MENU_BOTTOM, _MENU_ROW, _MENU_PAD = 270.8, 22.4, 8.3


def _marked(marked: Any) -> frozenset:
    """The parts to ring: ``True`` is every one (the dial's three and the gear page's humidity), falsy none,
    otherwise the names given (``"mode"``, ``"target"``, ``"now"``, ``"humidity"``)."""
    if marked is True:
        return frozenset((*RING_PARTS, "humidity"))
    return frozenset(marked) if marked else frozenset()


def _menu_top(count: int) -> float:
    """The open menu box's top edge for ``count`` modes listed: the menu and the Mode ring both read it."""
    return _MENU_BOTTOM - (count * _MENU_ROW + _MENU_PAD)


def thermostat_opened(view: Thermostat, marked: Any = False, menu: bool = False, frame: bool = True,
                      dial: bool = True) -> str:
    """The thermostat opened, on the 180 x 330 grid; ``menu`` draws the mode button's menu open on the modes in
    ``view.modes``. ``marked`` is the set of parts to ring, each on its own: ``"mode"`` (around the open menu, else
    the button), ``"target"`` (the dial; "Range" with two markers) and ``"now"`` (the reading line); ``True`` rings
    all three, ``False`` or empty none. ``frame=False`` leaves out the page behind, the name, the "Current" line and
    the gear, and nothing else (the strip's block). ``dial=False`` leaves the track bare: no band, marker or number
    (the levels picture draws its own pairs over it)."""
    lo, hi = view.scale
    at = lambda value: -135 + (min(max(value, lo), hi) - lo) / (hi - lo) * 270  # noqa: E731
    mid = lambda x, y, size, fill, text, extra="": _label(  # noqa: E731
        x, y, size, fill, text, 'text-anchor="middle" ' + extra)
    reads = current_reading(view) + (f" · Humidity {_deg(view.humidity)}%" if view.humidity is not None else "")
    parts = ([f'<rect x="2" y="2" width="176" height="326" rx="26" fill="{PAGE}"/>',
              mid(90, 23, 13, "#000", fit(view.name, 18), 'font-weight="600"'),
              mid(90, 38, 7.6, _GREY, reads, 'font-weight="500"')] if frame else [])
    parts.append(_arc(-135, 135, _TRACK, "round"))
    knob = view.mode == "auto" and bool(view.levels)
    ranged = knob or (view.mode == "auto" and view.low is not None and view.high is not None)
    if knob:  # the Level knob's own dial: its ends are the levels', whatever the scale
        dots, at, _ = _level_dial(view.levels[1], view.fahrenheit, view.levels[2])
        parts.append(dots)
    target = view.target if view.target is not None else round((lo + hi) / 2)
    if ranged and not knob:  # the knob's pair is drawn over the reading, as the levels picture draws it
        parts.append(_band(at(view.low), at(view.high), _WARM))
    elif dial and view.mode in ("heat", "cool", "auto"):  # Auto with no range and no knob: one dial, as Heat's
        parts.append(_band(-135, at(target), _COLD if view.mode == "cool" else _WARM, 1.0 if view.mode == "cool" else .88))
    if view.now is not None:
        x, y = _point(at(view.now))
        parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2" fill="#fff" stroke="#aeaeb2" stroke-width=".4"/>')
    if knob:
        parts += [_level_marks(at, *_level_pair(*_level_at(view))), _KEEP_BETWEEN]
    elif ranged:
        parts += [_handle(at(view.low), _LOW_RING), _handle(at(view.high), _HIGH_RING),
                  mid(90, 125.4, 7.2, _GREY, "KEEP BETWEEN", 'font-weight="600" letter-spacing=".3"'),
                  mid(71.3, 145, 19, "#000", _deg(view.low), 'font-weight="600"'),
                  mid(108.9, 145, 19, "#000", _deg(view.high), 'font-weight="600"'),
                  '<rect x="86" y="137.8" width="7.7" height="2.8" rx="1.2" fill="#c7c7cc"/>']
    elif dial and view.mode in ("heat", "cool", "auto"):  # Auto on one dial reads "AUTO TO", as its tile "Auto to 75°"
        parts += [_handle(at(target), _LOW_RING if view.mode == "cool" else _HIGH_RING),
                  mid(90, 121.6, 7.2, _GREY, f"{view.mode.upper()} TO", 'font-weight="600" letter-spacing=".3"'),
                  mid(90, 148.8, 28, "#000", _deg(target), 'font-weight="600"')]
    parts += ['<rect x="42.5" y="249.3" width="95.4" height="21.5" rx="10.7" fill="#e3e3e8"/>',
              mid(87, 262.2, 6.5, "#000", dict(THERMO_MODES)[view.mode], 'font-weight="500"'),
              '<path d="M125.3 258.3l1.7-1.7 1.7 1.7M125.3 261.5l1.7 1.7 1.7-1.7" fill="none" stroke="#000" '
              'stroke-width=".9" stroke-linecap="round" stroke-linejoin="round"/>']
    if frame:
        parts.append(_gear(158, 306.5, 7.1, 11.4))
    modes = [mode for mode in _MENU_ORDER if mode in view.modes] if menu else []
    if modes:
        top = _menu_top(len(modes))
        parts.append(f'<rect x="40.5" y="{top:.1f}" width="99.2" height="{_MENU_BOTTOM - top:.1f}" rx="9.5" fill="#fff" '
                     'stroke="#d1d1d6" stroke-width=".8" class="face"/>')
        for index, mode in enumerate(modes):
            y = top + 18.4 + index * _MENU_ROW
            parts.append(_label(60, y, 8, "#111", dict(THERMO_MODES)[mode]))
            if mode == view.mode:
                parts.append(f'<path d="M50.5 {y - 3:.1f}l2 2.4 4-5.6" fill="none" stroke="#111" stroke-width="1.1" '
                             'stroke-linecap="round" stroke-linejoin="round"/>')
    rings = _marked(marked)
    mark = lambda x, y, w, h, r, text, ly: [_ring(x, y, w, h, r),  # noqa: E731
                                            mid(90, ly, 9, MARK, text, 'font-weight="600"')]
    if "target" in rings:
        parts += mark(16, 63, 148, 132, 20, "Range" if ranged else "Target temperature", 207)
    if "mode" in rings:
        if modes:  # around the open menu's box
            parts += mark(36, _menu_top(len(modes)) - 4, 108, _MENU_BOTTOM - _menu_top(len(modes)) + 8, 12, "Mode", 287)
        else:  # around the closed button
            parts += mark(38, 245, 104, 30, 14, "Mode", 287)
    if "now" in rings:
        parts += mark(26, 29, 128, 13, 6, "Current temperature", 55)
    return "".join(parts)


def thermostat_gear_page(view: Thermostat, marked: Any = False) -> str:
    """The thermostat's gear page, on the settings page's grid; ``marked`` (``True`` or a set holding
    ``"humidity"``) highlights the humidity rows. The target and the reading are never ringed here."""
    marked = "humidity" in _marked(marked)
    reading = f"{_deg(view.now)}°"
    parts = [
        '<clipPath id="tgc"><rect x="2" y="2" width="176" height="326" rx="22"/></clipPath><g clip-path="url(#tgc)">',
        f'<rect x="2" y="2" width="176" height="326" fill="{PAGE}"/>',
        _label(8, 35, 11, "#000", reading, 'font-weight="600"'),
        _label(31, 26, 11, "#000", fit(view.name, 17), 'font-weight="600"'),
        _label(31, 42, 9, _GREY, fit(thermostat_status(view, gear=True), 30), 'font-weight="500"'),
        '<circle cx="160" cy="24" r="11" fill="#fff" stroke="#d1d1d6" stroke-width=".8" class="face"/>'
        '<path d="M155.5 19.5l9 9M164.5 19.5l-9 9" stroke="#000" stroke-width="1.6"/>',
        '<rect x="10" y="62" width="160" height="28" rx="12" fill="#fff" class="face"/>',
        _label(19, 80, 7, "#34c759", reading, 'font-weight="600"'),
        _label(38, 81, 11, "#000", fit(view.name, 17), 'font-weight="600"'),
        '<circle cx="158" cy="76" r="6" fill="#c7c7cc"/><path d="M155.6 73.6l4.8 4.8M160.4 73.6l-4.8 4.8" '
        'stroke="#fff" stroke-width="1.3"/>',
        _label(14, 112, 11, _GREY, "Hardware Display", 'font-weight="600"'),
        '<rect x="10" y="118" width="160" height="26" rx="10" fill="#fff" class="face"/>',
        _label(18, 135, 10, "#000", "Unit"),
        _label(156, 135, 10, "#c7c7cc", "Degrees Fahrenheit" if view.fahrenheit else "Degrees Celsius",
               'text-anchor="end"'),
        '<path d="M159.5 128.5l3 3-3 3" fill="none" stroke="#c7c7cc" stroke-width="1.1"/>',
    ]
    y = 156
    rows = ([("Desired Humidity", f"{_deg(view.humidity_target)}%", "#000")] if view.humidity_target is not None else []) + (
        [("Currently", f"{_deg(view.humidity)}%", _GREY)] if view.humidity is not None else [])
    if rows:
        if marked:
            parts.append(_ring(6, y - 4, 168, len(rows) * 26 + 8, 13))
        parts.append(f'<rect x="10" y="{y}" width="160" height="{len(rows) * 26}" rx="10" fill="#fff" class="face"/>')
        for index, (label, value, colour) in enumerate(rows):
            ry = y + index * 26
            if index:
                parts.append(f'<rect x="18" y="{ry}" width="152" height=".6" fill="#d1d1d6"/>')
            parts += [_label(18, ry + 17, 10, "#000", label), _label(162, ry + 17, 10, colour, value, 'text-anchor="end"')]
        if marked:
            parts.append(_label(90, y + len(rows) * 26 + 16, 9, MARK, "Humidity", 'text-anchor="middle" font-weight="600"'))
        y += len(rows) * 26 + (24 if marked else 12)
    parts += [f'<rect x="10" y="{y}" width="160" height="26" rx="10" fill="#fff" class="face"/>',
              _label(18, y + 17, 10, "#000", "Room"),
              _label(162, y + 17, 10, "#ff9f0a", "Choose…", 'text-anchor="end"'),
              _label(14, y + 48, 11, _GREY, "Automations", 'font-weight="600"'),
              "</g>"]
    return "".join(parts)


# --- A device of several accessories: the opened view is a window onto one strip ---
# The name, the count line and the gear stay; the strip of tall controls (and a Thermostat's block) is clipped below
# a hairline and, when it is taller than the window, glides down and back by itself (SMIL, no script).

THERMOSTAT_BLOCK_TOP, THERMOSTAT_BLOCK_BOTTOM = 60, 278
STRIP_TOP, STRIP_BOTTOM, STRIP_ROW_MAX = 80, 328, 2  # two to a row, as the phone draws them (owner, 2026-11-14/15)
SCROLL_PAUSE, SCROLL_WINDOW_SECONDS = 2, 3
_WINDOW_H = 330  # one window's height: SCROLL_WINDOW_SECONDS is the time to travel it


@dataclass(frozen=True)
class Block:
    """A type's own block in the strip: ``body`` is SVG drawn from y 0 on the 180-wide grid, ``height`` its height."""

    body: str
    height: float


def thermostat_block(view: Thermostat) -> Block:
    """The Thermostat's block: its dial, the mode button and the menu open on the modes picked; no name, no "Current"
    line, no gear. The drawing's ``THERMOSTAT_BLOCK_TOP`` is the block's 0."""
    return Block(f'<g transform="translate(0 {-THERMOSTAT_BLOCK_TOP})">{thermostat_opened(view, menu=True, frame=False)}</g>',
                 THERMOSTAT_BLOCK_BOTTOM - THERMOSTAT_BLOCK_TOP)


# A name under a control in the strip: its baseline below the control, the height it adds to the row, and the
# characters it keeps.
NAME_BELOW, NAME_H, NAME_FIT = 14, 18, 9


def _round_button(x: float, top: float, w: float, control: Control) -> str:
    """A round on/off button ``w`` across, its top at ``top``: filled in the accessory's colour with the icon white while
    on, light grey with the icon in its colour while off (an Outlet in a device whose primary is an Outlet, measured
    2026-11-15)."""
    draw, color = _control_draw(control.icon)
    r = w / 2
    fill = _ACCENT[control.icon] if control.on else "#e5e5ea"
    return (f'<circle cx="{x + r:g}" cy="{top + r:g}" r="{r:g}" fill="{fill}"/>'
            + draw(x + r, top + r, 0.75, "#fff" if control.on else color))


def _cell_bottom(control: Control) -> float:
    """How far below its row's top a control in the strip ends: the knob or slider (or the round button), the
    Direction button under it, and its name."""
    return ((PILL_W if control.round else PILL_H) + (DIRECTION_BELOW + DIRECTION_R if control.direction else 0)
            + (NAME_H if control.name else 0))


def count_line(ons) -> str:
    """The count a device of several shows: "All On" when every one is on, "All Off" when none is, else "N On"."""
    ons = [bool(on) for on in ons]
    return "All On" if all(ons) else "All Off" if not any(ons) else f"{sum(ons)} On"


def name_key(name: str) -> tuple:
    """How the opened view sorts names: case-insensitive, numbers by value ("Outlet 2" before "Outlet 10"; the numbers
    are unmeasured on the phone, only letters and single digits have been seen)."""
    return tuple((0, int(piece), "") if piece.isdecimal() else (1, 0, piece)
                 for piece in re.split(r"(\d+)", name.casefold()) if piece)


def strip_order(items: list, name_of) -> list:
    """The order the phone's opened view draws a device's accessories: the primary (the first) whatever its name, then
    the rest sorted by ``name_of(item)``, the name each publishes (measured on the phone, 2026-11-15). A Thermostat's
    dial goes to the top in ``_strip`` whatever its place here."""
    return items[:1] + sorted(items[1:], key=lambda item: name_key(name_of(item)))


def strip_row_max(blocks: list) -> int:
    """How many controls share a row of the strip: ``STRIP_ROW_MAX``, but one when the strip holds exactly three
    ``Control``s and every one is a round button, with or without a ``Block`` (a Thermostat's dial, which is not
    counted) in it: three Outlets alone, and three Outlets under a dial (measured on an iPhone 2026-11-16). A
    slider among them makes four controls, which stay two to a row (measured); so do three flip switches under a dial,
    and five or six round buttons (unmeasured)."""
    controls = [block for block in blocks if isinstance(block, Control)]
    if len(controls) == 3 and all(control.round for control in controls):
        return 1
    return STRIP_ROW_MAX


def _strip(blocks: list) -> tuple[str, float]:
    """The strip's drawing from y ``STRIP_TOP`` + 6 and where it ends. Neighbouring ``Control``s share a row, two
    (``STRIP_ROW_MAX``) at most; a ``Block`` ends the row before it and takes the full width. A ``Control`` with
    ``direction`` has its Direction button under its slider, as the Home app draws it (a Home app screenshot,
    2026-11-14), and its row is that much taller. A ``round`` control is a round button as wide as a slider, at the
    top of its row, sharing the row with sliders as the phone draws an Outlet (2026-11-15); a ``name`` is drawn under
    its control. A row is as tall as its tallest cell. Every ``Block`` (a Thermostat's dial) is drawn first, at the
    top, whichever accessory is primary, as the phone draws it (owner, 2026-11-15); the ``Control``s follow in the
    order given (``pages.device_picture`` gives the primary first, then the rest by name). Exactly three controls,
    every one a round button, a ``Block`` (the dial) not counted, are one to a row, centred (owner, 2026-11-16,
    ``strip_row_max``)."""
    y, out, row, n = STRIP_TOP + 6, [], [], 0
    row_max = strip_row_max(blocks)

    def flush() -> None:
        nonlocal y, row, n
        if not row:
            return
        x0 = 90 - (len(row) * PILL_W + (len(row) - 1) * PILL_GAP) / 2
        for index, control in enumerate(row):
            x = x0 + index * (PILL_W + PILL_GAP)
            below = PILL_W if control.round else PILL_H  # where the cell has ended so far, as ``_cell_bottom`` adds it
            if control.round:
                out.append(_round_button(x, y, PILL_W, control))
            else:
                out.append(_pill(x, y, PILL_W, PILL_H, PILL_R, control, f"sk{n}"))
            if control.direction:
                out.append(_direction_button(x + PILL_W / 2, y + below + DIRECTION_BELOW))
                below += DIRECTION_BELOW + DIRECTION_R
            if control.name:
                out.append(_label(x + PILL_W / 2, y + below + NAME_BELOW, 9, "#1c1c1e", fit(control.name, NAME_FIT),
                                  'text-anchor="middle"'))
            n += 1
        y += max(_cell_bottom(control) for control in row) + 16
        row = []

    for block in [b for b in blocks if not isinstance(b, Control)] + [b for b in blocks if isinstance(b, Control)]:
        if isinstance(block, Control):
            row.append(block)
            if len(row) == row_max:
                flush()
        else:
            flush()
            out.append(f'<g transform="translate(0 {y:g})">{block.body}</g>')
            y += block.height + 12
    flush()
    return "".join(out), y + 8


def strip_travel(blocks: list) -> float:
    """How far the strip moves in ``strip_window``: its end less the window's bottom, 0 when it fits."""
    return max(0, _strip(blocks)[1] - STRIP_BOTTOM)


def strip_window(name: str, status: str, blocks: list) -> str:
    """The inside of the opened view (the 180 x 330 grid) of a device of several accessories: the page, the name and
    the status line, a hairline, the strip of ``blocks`` (``Control`` or ``Block``, in the order to draw; ``_strip`` draws a ``Block`` first) clipped
    to the page and below the hairline, and the gear over it. The strip is still when it fits, else it glides
    down by ``strip_travel`` and back, pausing ``SCROLL_PAUSE`` seconds at each end."""
    body, end = _strip(blocks)
    travel = max(0, end - STRIP_BOTTOM)
    if travel:
        glide = travel / _WINDOW_H * SCROLL_WINDOW_SECONDS
        total = 2 * SCROLL_PAUSE + 2 * glide
        times = [0, SCROLL_PAUSE, SCROLL_PAUSE + glide, 2 * SCROLL_PAUSE + glide, total]
        moving = (f'<g>{body}<animateTransform attributeName="transform" type="translate" dur="{total:g}s" '
                  f'repeatCount="indefinite" calcMode="linear" keyTimes="{";".join(f"{t / total:.4f}" for t in times)}" '
                  f'values="0 0;0 0;0 {-travel:g};0 {-travel:g};0 0"/></g>')
    else:
        moving = f"<g>{body}</g>"
    return (
        f'<clipPath id="swin"><rect x="2" y="{STRIP_TOP}" width="176" height="{STRIP_BOTTOM - STRIP_TOP}"/></clipPath>'
        '<clipPath id="spage"><rect x="2" y="2" width="176" height="326" rx="26"/></clipPath>'
        f'<g clip-path="url(#spage)"><rect x="2" y="2" width="176" height="326" fill="{PAGE}"/>'
        f'<g clip-path="url(#swin)">{moving}</g>'
        + _label(90, 44, 19, "#000", fit(name, 15), 'text-anchor="middle" font-weight="500"')
        + _label(90, 66, 13, _GREY, fit(status, _LINE_CHARS), 'text-anchor="middle"')
        + f'<rect x="2" y="{STRIP_TOP - .8:g}" width="176" height=".8" fill="#d1d1d6"/>'
        + _gear(152, 302, 10) + "</g>"
    )


# A canvas claims more width than any flow dialog has (a desktop card is at most 580 px), so
# HA's markdown `img { max-width: 100% }` shrinks it to the dialog's width on every screen.
FILL_W = 1200


def canvas(zones: list[tuple[float, float, float, float, str, str]], height: float) -> str:
    """One picture laid out CANVAS_W wide from zones of ``(x, y, width, height, viewBox, inside)``,
    shown as wide as the dialog."""
    inner = "".join(
        f'<svg x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" viewBox="{box}">{body}</svg>'
        for x, y, w, h, box, body in zones
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{FILL_W}" height="{height * FILL_W / CANVAS_W:g}" '
        f'viewBox="0 0 {CANVAS_W} {height:g}">{inner}</svg>'
    )


TILE_BOX, VIEW_BOX = "0 0 180 180", "0 0 180 330"


# The credit every picture carries (GPL-3.0 section 7(b) term, header above). Every picture leaves through data_uri.
ATTRIBUTION = "<!-- Kitbash © 2026 frozenmartini, GPL-3.0 -->"


# The pictures in a dark dialog (owner, 2026-12-02: palette C). The drawing is never changed for it: one style block
# in each picture swaps a colour by the value of its ``fill`` or ``stroke`` attribute (CSS beats an SVG's own
# presentation attributes), and only while the page viewing it is dark (measured in Chromium, where that follows the
# page's colour scheme; other browsers unmeasured). The light neutrals become the Home app's dark
# greys, the text and the black strokes light, the icons and their discs lighter; the pink of the rings and their
# labels lighter, at the same width (owner: "Go with lighter pink, but don't make it thicker"). The sliders' fills,
# the dial's colour band and the Thermostat's heating / cooling reading keep their colours. White goes by a class,
# never by a shape's name or size: a white surface (a tile's face, a card or row of a gear page, a round button's
# face, the open mode menu, a small tile) carries ``face`` and turns dark grey; the picked segment of Manual / Auto
# carries ``pick`` and turns a lighter grey; every other white (the glyph on a lit control, a slider's knob, a
# toggle's knob, the dial's handles and its marker of the current reading, the Direction arrow) carries no class and
# stays white. This table is the palette's one home; ``dark_rules`` writes it as CSS.
DARK_SWAP = {
    "fill": {"#f2f2f7": "#3a3a3c", "#fafafc": "#3a3a3c", "#1c1c1e": "#f2f2f7", "#000": "#fff", "#111": "#f2f2f7",
             "#6e6e73": "#aeaeb2", "#8e8e93": "#aeaeb2", "#e5e5ea": "#5c5c60", "#e3e3e8": "#5c5c60",
             "#dcdce1": "#5c5c60", "#eeeef0": "#5c5c60", "#d1d1d6": "#6a6a6e", "#e5f1ff": "#2b5a8f",
             "#fff4d6": "#7a6220", "#fbf1c4": "#7a6a24", "#3a3a3c": "#e5e5ea",
             "#ff375f": "#ff7b93", "#0a84ff": "#5ab0ff", "#ffb300": "#ffc94d", "#f0c419": "#f7d64a"},
    "stroke": {"#ff375f": "#ff7b93", "#d1d1d6": "#6a6a6e", "#aeaeb2": "#77777b", "#c7c7cc": "#77777b",
               # the dial's empty track; the close button's cross and the mode button's arrows; the menu's tick; the
               # ceiling fan's blades, lightened as the Fan's icon is; the edge of a slider's white knob
               "#dcdce1": "#5c5c60", "#000": "#fff", "#111": "#f2f2f7", "#0a84ff": "#5ab0ff", "#e5e5ea": "#77777b"},
}
# The two classes the drawing sets on white shapes, and what each turns in the dark.
DARK_CLASSES = {"face": {"fill": "#4a4a4e"}, "pick": {"fill": "#77777b", "stroke": "#77777b"}}


def dark_rules(prefix: str = "") -> str:
    """The dark palette as CSS rules, each selector starting with ``prefix`` (none by default; a page that holds the
    pictures inline scopes them with its own, such as ``".kb "``). A rule selects by a ``fill`` or ``stroke`` value
    or by a class, never by an element's name or size."""
    rules = [f'{prefix}[{attr}="{light}"]{{{attr}:{dark}}}' for attr, pairs in DARK_SWAP.items()
             for light, dark in pairs.items()]
    rules += [f"{prefix}.{name}{{" + ";".join(f"{attr}:{value}" for attr, value in swap.items()) + "}"
              for name, swap in DARK_CLASSES.items()]
    return "".join(rules)


# Every picture's dark block: the rules, in force only while the page viewing the picture is dark.
_DARK_BLOCK = "<style>@media (prefers-color-scheme: dark){" + dark_rules() + "}</style>"
_ROOT = re.compile(r"<svg\b[^>]*>")


def data_uri(svg: str) -> str:
    """The SVG as a ``data:`` URI for a markdown image, with ATTRIBUTION in front and the dark block as the first thing
    inside its root ``<svg>``. A picture whose root cannot be found (or is empty, ``<svg …/>``) goes without the block."""
    root = _ROOT.search(svg)
    if root and not root.group(0).endswith("/>"):
        svg = svg[:root.end()] + _DARK_BLOCK + svg[root.end():]
    return "data:image/svg+xml;base64," + b64encode((ATTRIBUTION + svg).encode("utf-8")).decode("ascii")


# --- The levels picture: the opened Thermostat in Auto, as the screen draws a level number ---
# Drawn after the owner's screenshots of six levels: the pair
# of handles is one level, labelled "KEEP BETWEEN a – b" in the phone's unit, a short blue-to-orange arc with the
# dots of the other positions beyond it. Heat to's first stop is -12.25 °C and each level is 5.5555555 °C
# further (10 °F), with Cool to 5 °C above (types/thermostat/levels.py LEVEL_*; this module imports nothing, so
# they repeat here). The pair steps level 1 to N and back and loops, jumping from stop to stop (discrete SMIL, no
# script: an <img> runs none). Without animation the picture is level 1.

LEVEL_FIRST_C, LEVEL_STEP_C, LEVEL_GAP_C = -12.25, 5.5555555, 5.0
# A °C Home Assistant's recipe (levels.py C_LEVEL_*): first 1.0, 1.0 a level, Cool to 0.5 above.
C_LEVEL_FIRST_C, C_LEVEL_STEP_C, C_LEVEL_GAP_C = 1.0, 1.0, 0.5
LEVEL_STOP_SECONDS = 1


def _level_pair(index: int, fahrenheit: bool, celsius_recipe: bool = False) -> tuple[float, float, str, str]:
    """Level ``index`` (from 0): its Heat to and Cool to in the phone's unit, and their labels; ``celsius_recipe``:
    a °C Home Assistant's recipe, else the °F one."""
    first, step, gap = ((C_LEVEL_FIRST_C, C_LEVEL_STEP_C, C_LEVEL_GAP_C) if celsius_recipe
                        else (LEVEL_FIRST_C, LEVEL_STEP_C, LEVEL_GAP_C))
    low = first + index * step
    high = low + gap
    if fahrenheit:
        low, high = low * 1.8 + 32, high * 1.8 + 32
        return low, high, f"{round(low):d}", f"{round(high):d}"
    return low, high, f"{round(low, 1):g}", f"{round(high, 1):g}"


def level_stops(count: int) -> list[int]:
    """The levels the picture visits, from 1: 1 to N and back to 2, so 2N - 2 stops a loop (one for N = 1)."""
    return list(range(1, count + 1)) + list(range(count - 1, 1, -1))


def _level_at(view: Thermostat) -> tuple[int, bool, bool]:
    """``_level_pair``'s arguments for the level ``view`` shows, clamped to its levels."""
    index, count, celsius_recipe = view.levels
    return min(max(index, 0), max(count, 1) - 1), view.fahrenheit, celsius_recipe


def _level_dial(count: int, fahrenheit: bool, celsius_recipe: bool):
    """The Level knob's dial for ``count`` levels in the phone's unit: its dots (one per level's Heat to, and the
    top Cool to), the angle of a value on it, and every level's pair (``_level_pair``)."""
    pairs = [_level_pair(index, fahrenheit, celsius_recipe) for index in range(max(count, 1))]
    lo, hi = pairs[0][0], pairs[-1][1]
    at = lambda value: -135 + (min(max(value, lo), hi) - lo) / (hi - lo) * 270  # noqa: E731  (a reading off the dial sits at its end)
    dots ="".join('<circle cx="{:.2f}" cy="{:.2f}" r="1.5" fill="#aeaeb2"/>'.format(*_point(at(value)))
                   for value in [low for low, _, _, _ in pairs] + [hi])
    return dots, at, pairs


def _level_marks(at, low: float, high: float, low_label: str, high_label: str) -> str:
    """One level's pair: its short band, its two handles and "a – b"."""
    return (_band(at(low), at(high), _WARM) + _handle(at(low), _LOW_RING) + _handle(at(high), _HIGH_RING)
            + _label(90, 145, 19, "#000", f"{low_label} – {high_label}", 'text-anchor="middle" font-weight="600"'))


_KEEP_BETWEEN = _label(90, 125.4, 7.2, _GREY, "KEEP BETWEEN", 'text-anchor="middle" font-weight="600" letter-spacing=".3"')


def thermostat_levels_svg(view: Thermostat, levels, fahrenheit: bool, celsius_recipe: bool = False) -> str:
    """The opened Thermostat in Auto drawn for ``len(levels)`` levels (the device's, never a fixed count),
    the dial in the phone's unit: one dot per level position (Heat to's, and the top Cool to), the pair as a short arc with its
    handles and the label "KEEP BETWEEN a – b", stepping through the levels as ``level_stops`` says."""
    count = max(len(levels), 1)
    dots, at, pairs = _level_dial(count, fahrenheit, celsius_recipe)
    lo, hi = pairs[0][0], pairs[-1][1]
    # The dial as the pair's own grid; Auto with no range of its own, so the base draws no pair.
    base = Thermostat(view.name, "auto", view.now, None, None, None, view.humidity, view.humidity_target,
                      (lo, hi), view.modes, fahrenheit)
    parts = [thermostat_opened(base, dial=False), dots]
    stops = level_stops(count)
    seconds = len(stops) * LEVEL_STOP_SECONDS
    for index, pair in enumerate(pairs):
        shown = "visible" if index == 0 else "hidden"
        animation = ""
        if len(stops) > 1:
            values = ";".join("visible" if stop == index + 1 else "hidden" for stop in stops)
            animation = (f'<animate attributeName="visibility" calcMode="discrete" dur="{seconds}s" '
                         f'repeatCount="indefinite" values="{values}"/>')
        parts.append(f'<g visibility="{shown}">' + animation + _level_marks(at, *pair) + "</g>")
    parts.append(_KEEP_BETWEEN)
    return canvas([((CANVAS_W - VIEW_W) / 2, 0, VIEW_W, VIEW_H, VIEW_BOX, "".join(parts))], VIEW_H)
