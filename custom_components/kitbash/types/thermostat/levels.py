"""The Thermostat's Auto levels: Heat to and Cool to as a level source's levels, on two grids.

A level source is a number (its whole values), a select (its options, in order) or a climate's fan modes. Two recipes, picked by Home Assistant's own temperature unit when the accessory is built: the saved
one for a °F phone, and the °C one the owner gave (unmeasured, for the house check).

Pure: nothing here imports Home Assistant or HAP-python.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ...engine.matching import MAX_LEVELS

LEVEL_SPEED_MIN = -12.25  # the °F phone's recipe: the first pair reads 10–19 °F
LEVEL_STEP = 5.5555555  # 10 °F a hair under, so the °F slider lands every level (ceil(step × 1.8))
LEVEL_GAP = 5.0  # Cool to above Heat to, as the dummy published it in the owner's measured six-level run (2026-11-07)
LEVEL_ROOM = 2.5  # Heat to's room above its last position (measured 2026-11-05 14:53); Heat to's alone

# The °C recipe (the owner: "HomeKit for C user takes 0.5 degree steps. So level knob becomes 1.0-1.5,
# 2.0-2.5, 3.0-3.5"): level n reads n.0 to n.5 °C. Unmeasured on a phone: the house check corrects them.
C_LEVEL_SPEED_MIN = 1.0  # the first lower marker (plain: no measurement says it needs the °F one's hair below)
C_LEVEL_STEP = 1.0  # one level per 1 °C (plain: no °C slider rounding is measured)
C_LEVEL_GAP = 0.5  # the upper marker 0.5 above the lower
C_LEVEL_ROOM = 0.5  # Heat to's room above its last position
CELSIUS = "°C"  # Home Assistant's unit that picks the °C recipe; any other keeps the saved °F one


@dataclass(frozen=True)
class LevelHandles:
    """Auto's two handles as a level number's levels, lifted from the removed Auto speed dummy with
    ``split_grids=True, handle_step=step`` (model.py 1794–1946 at 501cd09): Heat to on its grid from ``speed_min``,
    Cool to on the same grid ``gap`` up, one level per step. Level ``i`` is ``values[i]``."""

    entity_id: str
    values: tuple
    speed_min: float = LEVEL_SPEED_MIN
    step: float = LEVEL_STEP
    gap: float = LEVEL_GAP
    # Not fields (a saved number entry on the °F recipe keeps today's model): ``SourceLevels`` makes them fields.
    room = LEVEL_ROOM
    kind = "number"
    attribute = None
    service = None

    def __post_init__(self):
        object.__setattr__(self, "values", tuple(self.values))
        if not self.values or len(self.values) > MAX_LEVELS or not self.step > 0 or not self.gap > 0:
            raise ValueError("levels")

    @property
    def last(self):
        """Heat to's last position, the top level's."""
        return round(self.speed_min + (len(self.values) - 1) * self.step, 10)

    @property
    def speed_max(self):
        """Heat to's top: its last position plus its room (without the room the top pair draws stretched). Cool to
        takes none of it."""
        return round(self.last + self.room, 10)

    @property
    def handle_margin(self):
        """How far each handle's maxValue sits above its top: 0.1 °C, or half the gap or step if smaller (the
        dummy's ``handle_margin``)."""
        return round(min(self.gap, self.step, 0.2) / 2, 10)

    @property
    def heating_props(self):
        return {"minValue": self.speed_min, "maxValue": round(self.speed_max + self.handle_margin, 10),
                "minStep": self.step}

    @property
    def cooling_props(self):
        """Heat to's grid moved up by the gap; its maxValue just above the top level's Cool to, so the dial ends at
        the top level."""
        top = self.last + self.gap
        return {"minValue": round(self.speed_min + self.gap, 10), "maxValue": round(top + self.handle_margin, 10),
                "minStep": self.step}

    def index_of(self, value):
        """The level whose Heat to position is nearest ``value``, clamped to the levels."""
        index = round((float(value) - self.speed_min) / self.step)
        return min(max(index, 0), len(self.values) - 1)

    def on_handle(self, value):
        return self.handles(self.index_of(value))[0]

    def handles(self, index):
        """Heat to and Cool to for a level index."""
        heating = round(self.speed_min + index * self.step, 10)
        return heating, round(heating + self.gap, 10)

    def level_from(self, heating, cooling, current):
        """The level a handle write asks for: Heat to's if it moved, else Cool to's less the gap (the dummy's
        ``speed_from``); else ``current``."""
        heat_to, cool_to = self.handles(current)
        if heating is not None and abs(float(heating) - heat_to) > 1e-6:
            return self.index_of(heating)
        if cooling is not None and abs(float(cooling) - cool_to) > 1e-6:
            return self.index_of(float(cooling) - self.gap)
        return current

    def index_for(self, state):
        """The level index of the source's state (a select's state, a climate's fan mode: its place in the list; a
        number's: the level equal to it), or None when it is not one of the levels (unavailable included)."""
        if self.kind != "number":
            return self.values.index(state) if state in self.values else None
        try:
            value = float(state)
        except (TypeError, ValueError):
            return None
        return next((i for i, level in enumerate(self.values) if math.isclose(float(level), value, abs_tol=1e-6)), None)


@dataclass(frozen=True)
class SourceLevels(LevelHandles):
    """``LevelHandles`` for what today's cannot hold: a select, a climate's fan modes (``attribute`` written with
    ``service``) or the °C recipe (its ``room``). Separate, so a number entry on the °F recipe keeps today's model."""

    room: float = LEVEL_ROOM
    kind: str = "number"
    attribute: str | None = None
    service: str | None = None


def level_handles(entity_id, values, *, unit, kind="number", attribute=None, service=None):
    """The level handles for a level source on Home Assistant's ``unit``: the °C recipe on ``CELSIUS``, else
    the saved °F one. A number on the °F recipe is today's ``LevelHandles``, unchanged."""
    if unit == CELSIUS:
        recipe = dict(speed_min=C_LEVEL_SPEED_MIN, step=C_LEVEL_STEP, gap=C_LEVEL_GAP, room=C_LEVEL_ROOM)
    elif kind == "number":
        return LevelHandles(entity_id, tuple(values))
    else:
        recipe = {}
    return SourceLevels(entity_id, tuple(values), kind=kind, attribute=attribute, service=service, **recipe)
