"""The Thermostat's dial: the range rule for Heat to and Cool to, the TargetTemperature properties, the grid a write
snaps to, and what each mode's target is.

Pure: nothing here imports Home Assistant or HAP-python. Every conversion to °C is ``control.to_celsius_exact``, except
``place``'s, which works a °C entity's range in °F and back.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ...control import _scale, to_celsius_exact
from ...model import on_grid

# The thermostat's least gap between Heat to and Cool to, in °C, as HA's own HomeKit bridge keeps it.
RANGE_DEADBAND = 5
EDGE_C = 0.05  # °C past each end of the dial
DEFAULT_STEP_C = 0.5  # the dial's step when the target entity names none


def resolve_range(low, high, new_low=None, new_high=None, minimum=None, maximum=None, deadband=RANGE_DEADBAND):
    """Heat to and Cool to after a write of either or both: the side not written keeps its value, the pair
    never inverts (the side written wins, the other kept ``deadband`` away), and both stay within bounds.
    HA's ``resolve_target_temp_range``, ordered (low, high)."""
    enforced = False
    if new_high is not None:
        high = new_high
        if high < low:
            low, enforced = high - deadband, True
    if new_low is not None:
        low = new_low
        if low > high:
            high, enforced = low + deadband, True
    if maximum is not None:
        high = min(high, maximum)
    if minimum is not None:
        low = max(low, minimum)
    if enforced and high - low < deadband:
        if maximum is not None and high >= maximum:
            low = high - deadband if minimum is None else max(minimum, high - deadband)
        else:
            high = low + deadband if maximum is None else min(maximum, low + deadband)
    return low, high


def dial_step(step, unit):
    """The dial's minStep in °C: the entity's step, else 0.5 °C. A whole number of °F is written
    a hair under, rounded down to 7 decimals (1 °F → 0.5555555), as the °F slider steps ceil(step × 1.8)."""
    try:
        step = float(step) if step else 0.0
    except (TypeError, ValueError):
        step = 0.0
    if not step > 0:
        return DEFAULT_STEP_C
    if _scale(unit) != "F":
        return step
    if math.isclose(step, round(step), abs_tol=1e-9):
        return (math.ceil(round(step / 1.8 * 1e7, 6)) - 1) / 1e7
    return round(step / 1.8, 7)


def dial_props(low, high, step, unit):
    """TargetTemperature's properties for a dial from ``low`` to ``high`` in ``unit``: each edge
    0.05 °C past the exact °C, rounded to 4 decimals, so it sits off a whole °F's value (measured: −11.7 lands
    11 °F, −11.6667 does not)."""
    return {"minValue": round(to_celsius_exact(low, unit) - EDGE_C, 4),
            "maxValue": round(to_celsius_exact(high, unit) + EDGE_C, 4),
            "minStep": dial_step(step, unit)}


@dataclass(frozen=True)
class DialSpec:
    """The Thermostat's dial in °C: its range, its step and the TargetTemperature properties."""

    low_c: float
    high_c: float
    step_c: float
    properties: dict

    def snap(self, value):
        """A write on the dial's grid, counted from ``low_c`` (pyhap snaps from 0)."""
        return on_grid(value, self.low_c, self.high_c, self.step_c)


@dataclass(frozen=True)
class ModeTarget:
    """What a mode's TargetTemperature is: ``dial`` (sent, clamped to the limit when set), ``two_dials`` (the
    thresholds) or ``levels`` (the handles pick a level). Limits in °C, None for a side with none."""

    kind: str
    low_c: float | None = None
    high_c: float | None = None

    def clamp(self, value):
        value = float(value)
        if self.low_c is not None:
            value = max(value, self.low_c)
        if self.high_c is not None:
            value = min(value, self.high_c)
        return value


# ---- Where the dial's range is placed at Add.

PLACE_WIDTH_F = {"heat": 40, "cool": 40, "both": 60}  # at or under: the entity's own range is kept
PLACE_HALF_F = {"heat": 20, "cool": 20, "both": 30}  # wider, with a readable target: centred, ± this
PLACE_FIXED_F = {"cool": (50, 90), "heat": (60, 100), "both": (45, 105)}  # wider, no readable target
NOT_COOL = ("dry", "fan_only")  # a Cool row holding a climate's dry or fan_only is not cooling


def dial_kind(heat, cool):
    """The dial's kind from the picks: ``"heat"`` (Heat only), ``"cool"`` (Cool only), ``"both"``, or None.
    ``heat`` / ``cool`` are the state picked in that row (None when empty); a Cool row holding ``dry`` or
    ``fan_only`` is not Cool."""
    cool = cool if cool is not None and str(cool).strip().casefold().replace(" ", "_") not in NOT_COOL else None
    if heat is not None and cool is not None:
        return "both"
    return "heat" if heat is not None else "cool" if cool is not None else None


def _readable(value):
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):  # a huge int is no target either
        return None
    return value if math.isfinite(value) else None


def place(ranges, target, unit, kind, step=None):
    """The dial's lowest and highest at Add, in the entity's ``unit``. ``ranges``: a list of ``(min, max)``, today
    the one target entity's (the Target is one number); a longer list would use the range its pairs share.
    ``target``: the target's live value (unreadable, or outside the range, is no target). ``kind``: ``dial_kind``'s.
    Worked in °F: a range at or under 40 °F wide (one side) or 60 °F (both) is kept as it is; wider, centred on the
    target rounded to a whole degree, ± 20 or ± 30, cut off at the range; with no readable target cooling 50–90,
    heating 60–100, both 45–105, cut off at the range; a window that misses the range keeps the range. A °C
    entity's result is converted back and put on its ``step``, counted from the range's minimum. No kind: the range
    as it is."""
    low = max(float(lo) for lo, _ in ranges)
    high = min(float(hi) for _, hi in ranges)
    fahrenheit = _scale(unit) == "F"
    to_f = (lambda v: v) if fahrenheit else (lambda v: v * 1.8 + 32)
    from_f = (lambda v: v) if fahrenheit else (lambda v: (v - 32) / 1.8)
    low_f, high_f = to_f(low), to_f(high)
    if kind not in PLACE_WIDTH_F or high_f - low_f <= PLACE_WIDTH_F[kind] + 1e-9:
        return low, high
    value = _readable(target)
    if value is not None and low <= value <= high:
        centre = math.floor(to_f(value) + 0.5)
        new_low, new_high = centre - PLACE_HALF_F[kind], centre + PLACE_HALF_F[kind]
    else:
        new_low, new_high = PLACE_FIXED_F[kind]
    new_low, new_high = from_f(max(new_low, low_f)), from_f(min(new_high, high_f))
    try:
        grid = float(step) if step else 0.0
    except (TypeError, ValueError):
        grid = 0.0
    if grid > 0:
        new_low, new_high = (low + round((v - low) / grid) * grid for v in (new_low, new_high))
    new_low, new_high = round(max(new_low, low), 4), round(min(new_high, high), 4)
    if new_high - new_low <= 1e-9:  # the window misses the range (all of it above 100 °F, say): the range as it is
        return low, high
    return new_low, new_high
