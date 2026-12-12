"""Behaviour units a HomeKit accessory delegates to.

``Direction`` shows a fan direction from its source and sends a tapped one at once, the power on or off.
``PowerOnRepeat`` sends a row's other calls again, each second, after a tap that turned its power on. ``Momentary``
presses or runs a momentary source (a button, input_button, scene or script) on a tap On, and shows On going back Off
after ``MOMENTARY_RESET_SECONDS``. All are ``Unit``s (``homekit/units.py``); ``UNITS`` names them for a declaration's
``behaviours``.
"""

from __future__ import annotations

import asyncio
from typing import Any

from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
)
from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.helpers.event import async_call_later

from ..const import CONF_DIRECTION, MOMENTARY_RESET_SECONDS
from ..control import DIRECTION_OFF_INDEX, direction_from_index, direction_to_index
from ..recovery import readable
from ..model import (
    NUMBER_DOMAINS,
    SELECT_DOMAIN,
)
from .units import Unit

ATTR_DIRECTION = "direction"
SERVICE_SET_DIRECTION = "set_direction"
FAN_DOMAIN = "fan"


class Direction(Unit):
    """A fan's direction, as HA's bridge has it: the button shows the source's direction
    (lit is On, HAP 0), the unlit button while it reads ``unknown`` or a value outside the pair, "No Response" while
    the source is ``unavailable`` or missing; a tap is sent at once, the fan on or off. Every hook is a no-op when
    no direction is bound."""

    def read(self) -> int | None:
        """The live direction as a HomeKit index, or ``None`` (unreadable, or not one of the pair)."""
        direction = self.source
        if direction is None:
            return None
        state = self.host.hass.states.get(direction.entity_id)
        if not readable(state):
            return None
        raw = state.attributes.get(ATTR_DIRECTION) if direction.domain == FAN_DOMAIN else state.state
        if direction.domain in NUMBER_DOMAINS:
            on = self.host._control(state, CONF_DIRECTION).is_on(raw)
            raw = None if on is None else STATE_ON if on else STATE_OFF
        return direction_to_index(direction, raw)

    def _char(self) -> Any:
        return next((char for _, row, char in self.host.slots if self.host._owner(row) is self), None)

    # -- unit hooks ------------------------------------------------------------------------------
    def seed(self, row: Any) -> Any:
        """The direction row's first value: the live direction, else the unlit button."""
        value = self.read()
        return DIRECTION_OFF_INDEX if value is None else value

    def after_apply(self, entity_id: str) -> None:
        """The direction source reported: its direction, the unlit button when unreadable; nothing while
        ``unavailable`` (the button answers "No Response" then)."""
        direction = self.source
        if direction is None or entity_id != direction.entity_id:
            return
        if self._unavailable(self.host.hass.states.get(direction.entity_id)):
            return
        value = self.read()
        self.host._push(self.host.char_direction, DIRECTION_OFF_INDEX if value is None else value,
                        direction.entity_id)

    def fault(self, iid: int | None) -> bool:
        """"No Response" on the direction button while its source is ``unavailable`` or missing."""
        if self.source is None:
            return False
        char = self._char()
        return bool(char is not None and iid == self.host.iid_manager.get_iid(char)
                    and self._unavailable(self.host.hass.states.get(self.source.entity_id)))

    def behave(self, row: Any, value: Any) -> None:
        """A direction tap, at its place in the batch: sent at once through the base's ``_call`` (a scalar source's
        own value through its control)."""
        direction = self.source
        if direction is None:
            return
        target = direction_from_index(direction, int(value))
        domain = direction.domain
        if domain == FAN_DOMAIN:
            service, payload = SERVICE_SET_DIRECTION, {ATTR_DIRECTION: target}
        elif domain == SELECT_DOMAIN:
            service, payload = "select_option", {"option": target}
        else:
            service, payload = SERVICE_TURN_ON if target else SERVICE_TURN_OFF, {}
        self.host._call(domain, service, {ATTR_ENTITY_ID: direction.entity_id, **payload}, role=CONF_DIRECTION)


# The power-on repeat: the row's other calls go this many times in all, the first by the
# tap's own in-order send right after the power-on call returned, then one each ``POWER_ON_REPEAT_SECONDS``.
POWER_ON_SENDS = 6
POWER_ON_REPEAT_SECONDS = 1


class PowerOnRepeat(Unit):
    """After a tap that turned a row's power on, its other calls (the Extra command) go again each second until
    ``POWER_ON_SENDS`` have gone in all; by count and time only, no readback of the mode decides anything (a device
    that ignores a mode for a few seconds after power-on reports the mode as taken all the same).

    The unit serves the row of its ``role``. It hears the row's in-order send (``sent_in_order``): a call whose role
    is the unit's is the row's own source's call, the power; the grammar puts a power call there only when the
    switch did not read on before the tap, so power present and other calls present means the tap turned
    the power on. From mode to mode there is no power call and nothing repeats; a plain ``on`` is not sent in order
    and never reaches the unit. Only the other calls are repeated, never the power.

    Stops, each traced: a newer write of the row (``wrote``: a planned write, so a resend the mode unit vetoes does
    not count), the power entity reading ``off`` at a tick (someone turned the device off), the power or an Extra
    command entity reading ``unavailable`` or gone at a tick (``unknown`` is not: a switch's own state may lag
    its ``turn_on``), a write the declaration names in ``chain_enders`` (``chain_ended``: a target set starts the
    device's own mode), and ``stop``. A repeat's send goes through ``host._call`` (its stopped check), never
    ``host._send``: no unit's ``allow`` or ``before_call`` sees it, because it is not a tap. A failed send changes
    nothing: the rest still go."""

    def __init__(self, host: Any, source: Any = None) -> None:
        super().__init__(host, source)
        self.calls: tuple = ()
        self.power_entity_id: str | None = None
        self.count = 0
        self.timer: CALLBACK_TYPE | None = None
        self.tasks: set[asyncio.Task] = set()  # every send still running: a slow one may overlap the next tick's
        self.stopped = False

    def _mine(self, row: Any) -> bool:
        return getattr(row, "role", None) == self.role

    def _end(self, why: str) -> None:
        """Stop repeating, with the reason; nothing when no repeat is running."""
        self._cancel_timer()
        if not self.calls:
            return
        self.host.trace.event("repeat_stopped", why=why, sent=self.count, of=POWER_ON_SENDS)
        self.calls = ()

    def _arm(self) -> None:
        self.timer = async_call_later(self.host.hass, POWER_ON_REPEAT_SECONDS, self._tick)

    @callback
    def _tick(self, _now: Any) -> None:
        """One second on: the power still on (not reading off) and every entity of the chain there (none
        ``unavailable``), the next tick armed first, then the send."""
        self.timer = None
        if self.stopped or not self.calls:
            return
        states = self.host.hass.states
        state = states.get(self.power_entity_id)
        if state is not None and state.state == STATE_OFF:
            self._end("power reads off")
            return
        entities = (self.power_entity_id, *(call[2].get(ATTR_ENTITY_ID) for call in self.calls))
        if any(self._unavailable(states.get(entity_id)) for entity_id in entities if isinstance(entity_id, str)):
            self._end("unavailable")
            return
        self.count += 1
        if self.count < POWER_ON_SENDS:
            self._arm()
        task = self.host.hass.async_create_task(self._send(self.count, self.calls), eager_start=False)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        if self.count >= POWER_ON_SENDS:
            self.host.trace.event("repeat_done", sent=self.count, of=POWER_ON_SENDS)
            self.calls = ()

    async def _send(self, number: int, calls: tuple) -> None:
        """Send ``number`` of ``POWER_ON_SENDS``: the calls in order, each awaited (a failure is the base's to log)."""
        for domain, service, data, role in calls:
            self.host.trace.event("repeat", send=number, of=POWER_ON_SENDS, domain=domain, service=service)
            result = self.host._call(domain, service, dict(data), role=role)
            if result is not False:
                await result

    # -- unit hooks ------------------------------------------------------------------------------
    def wrote(self, row: Any, value: Any) -> None:
        """A newer write of the row: its own send takes over, whatever it is (Off included)."""
        if self._mine(row):
            self._end("newer tap")

    def chain_ended(self, why: str) -> None:
        """A target or marker set during the chain: the device starts its own mode, so the repeat ends."""
        self._end(why)

    def sent_in_order(self, row: Any, value: Any, calls: tuple) -> None:
        if self.stopped or not self._mine(row):
            return
        power = [call for call in calls if call[3] == self.role]
        extra = tuple(call for call in calls if call[3] != self.role)
        if not power or not extra:
            return
        self._end("newer tap")  # a repeat still running belongs to an earlier tap
        self.power_entity_id = power[-1][2].get(ATTR_ENTITY_ID)
        self.calls = extra
        self.count = 1
        self.host.trace.event("repeat", send=1, of=POWER_ON_SENDS, why="the tap's own send, power turned on")
        self._arm()

    async def stop(self) -> None:
        self.stopped = True
        self._end("unload")
        await self._cancel_tasks(*self.tasks)


# What a tap On sends to a momentary source, by its domain (HA's bridge's ``Switch.set_state`` for its "activate only"
# domains): a script is run as its own service with no data, the others are sent their entity.
MOMENTARY_SERVICE = {"button": "press", "input_button": "press", "scene": "turn_on"}  # literal: tests lift it
MOMENTARY_CHAR = "On"


class Momentary(Unit):
    """A momentary source behind a Switch's or an Outlet's ``On``, exactly as HA's HomeKit bridge has its "activate only"
    switch (``type_switches.Switch``), with ``MOMENTARY_RESET_SECONDS`` (5 s) for HA's 10:

    - a tap On sends ``button.press``, ``input_button.press``, ``scene.turn_on`` (with the entity), or runs the script as
      ``script.<object_id>`` with no data;
    - a tap Off sends nothing;
    - each tap On starts its own timer, none restarted or cancelled, that sets ``On`` back to Off and sends nothing
      (an earlier tap's timer may turn it Off sooner, as in HA);
    - the source's state is never read (the row is a ``BEHAVIOUR`` row, which no state push reads); ``On`` starts Off;
    - "No Response" on ``On`` while the source is ``unavailable`` or missing; ``unknown`` (a button never pressed)
      answers.

    The row is no recovery part (``recovery=False``), so a restart inside the 5 s never restores an On. The one
    difference from HA: the timers still waiting are cancelled at ``stop``, so nothing is pushed after unload. Its
    ``source`` is the entity id."""

    def __init__(self, host: Any, source: Any = None) -> None:
        super().__init__(host, source)
        self.timers: set = set()  # each tap's reset canceller, until it fires
        self.stopped = False

    def _char(self) -> Any:
        """``On``: found by name, since the Outlet's ``OutletInUse`` row has the same role."""
        return next((char for _, row, char in self.host.slots if row.char == MOMENTARY_CHAR), None)

    # -- unit hooks ------------------------------------------------------------------------------
    def seed(self, row: Any) -> Any:
        """``On`` starts Off."""
        return False

    def fault(self, iid: int | None) -> bool:
        """"No Response" on ``On`` while the source is ``unavailable`` or missing."""
        char = self._char()
        return bool(self.source and char is not None and iid == self.host.iid_manager.get_iid(char)
                    and self._unavailable(self.host.hass.states.get(self.source)))

    def behave(self, row: Any, value: Any) -> None:
        """A tap: Off sends nothing; On presses or runs the source, then arms its own reset."""
        if self.stopped or not value or not self.source:
            return
        domain, object_id = self.source.split(".", 1)
        if domain == "script":
            service, data = object_id, {}
        else:
            service, data = MOMENTARY_SERVICE[domain], {ATTR_ENTITY_ID: self.source}
        self.host.trace.event("momentary_press", domain=domain, service=service)
        self.host._call(domain, service, data, role=self.role)
        cancel: list = []

        @callback
        def reset(_now: Any) -> None:
            self.timers.discard(cancel[0])
            self._reset()

        cancel.append(async_call_later(self.host.hass, MOMENTARY_RESET_SECONDS, reset))
        self.timers.add(cancel[0])

    def _reset(self) -> None:
        """``On`` back to Off, as HA's ``reset_switch``: notified only when it changes; nothing is sent."""
        if self.stopped:
            return
        char = self._char()
        if char is None:
            return
        self.host.trace.event("momentary_reset", entity=self.source)
        self.host._put(char, False, self.source)

    async def stop(self) -> None:
        self.stopped = True
        for cancel in list(self.timers):
            cancel()
        self.timers.clear()


# A declaration's ``behaviours`` may name a unit by its class name here, or give a ``Unit`` subclass itself.
UNITS = {"Direction": Direction, "PowerOnRepeat": PowerOnRepeat, "Momentary": Momentary}
