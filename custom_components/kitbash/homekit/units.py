"""The behaviour-unit base: one class whose hooks the generic accessory calls, each a no-op here.

Pure: the standard library only, so the tests import it and every type's own units (``types/<id>/units.py``)
subclass it without Home Assistant. A unit reaches Home Assistant only through its ``host`` (the accessory:
``host.hass``, ``host._push``, ``host._recovery``, ...).

A declaration names its units in ``behaviours`` as ``(unit, role, attr)``: ``unit`` is a ``Unit`` subclass, or the
name of one in ``homekit/behaviours.py``'s ``UNITS``. ``homekit/generic.py`` builds them in that order before the
services (``build``), binds each at ``attr``, and then calls every hook on every unit in that order:

- ``before_apply`` / ``after_apply``: around the base's ``_apply_state`` for one entity's state;
- ``skip``: first in ``_update_from_state``; when any unit says ``True`` the rest of the update is skipped (the
  base's closing recovery sync still runs);
- ``before_reads`` / ``after_reads``: after ``skip``, around the rows' reads (``after_reads`` before a derived row
  is pushed);
- ``fault``: "No Response" for an instance id when any unit says so;
- ``allow``: before a row's write is planned; any ``False`` vetoes it; ``wrote``: after a row's calls are sent;
- ``before_call``: just before a planned call is sent; ``native_start`` instead of it when a start made the call
  start its source with its setting; ``call_failed``: after a sent call failed; ``sent_in_order``: after a row
  marked ``in_order`` had every call sent one after another and the last returned (with the calls that went);
  ``chain_ended``: a write the declaration names in ``chain_enders`` ended a running power-on chain;
- ``seed`` / ``behave``: a behaviour-owned row's first value and its write, asked of the unit that owns the row
  (the first whose ``role`` is the row's ``owner``, else the row's role);
- ``stop``: when the accessory stops.
"""

from __future__ import annotations

import asyncio
from typing import Any


class Unit:
    """A behaviour unit: state an accessory keeps between reads and writes, with a no-op for every hook."""

    role: str | None = None  # the declaration's role for this unit; set by ``build``

    def __init__(self, host: Any, source: Any = None) -> None:
        self.host = host
        self.source = source

    @classmethod
    def build(cls, host: Any, role: str | None, source: Any, units: list, driver: Any) -> Unit:
        """The unit for ``host``, over the source of the role's first declared row. ``units`` are the ones
        already built (a unit that needs another takes it from there); ``driver`` is the accessory's driver."""
        unit = cls(host, source)
        unit.role = role
        return unit

    # -- HA -> HomeKit ---------------------------------------------------------------------------
    def before_apply(self, entity_id: str) -> None:
        """Before a state of ``entity_id`` is applied."""

    def after_apply(self, entity_id: str) -> None:
        """After a state of ``entity_id`` is applied."""

    def skip(self, entity_id: str, state: Any) -> bool:
        """Whether this state push reads no row (asked first; the recovery's closing sync still runs)."""
        return False

    def before_reads(self, entity_id: str) -> None:
        """After ``skip``, before the rows are read."""

    def after_reads(self, entity_id: str) -> None:
        """After the rows are read, before a derived row is pushed."""

    def fault(self, iid: int | None) -> bool:
        """Whether the characteristic at ``iid`` shows "No Response" for this unit's reason."""
        return False

    def seed(self, row: Any) -> Any:
        """The first value of a row this unit owns."""
        return row.seed

    # -- HomeKit -> HA ---------------------------------------------------------------------------
    def allow(self, row: Any, value: Any) -> bool:
        """Whether a row's write of ``value`` is planned at all."""
        return True

    def behave(self, row: Any, value: Any) -> None:
        """A write of a row this unit owns, at its place in the batch."""

    def wrote(self, row: Any, value: Any) -> None:
        """After a row's calls are sent."""

    def before_call(self, call: tuple) -> None:
        """Just before a planned ``(domain, service, data, role)`` call is sent."""

    def native_start(self, call: tuple) -> None:
        """Instead of ``before_call``, when a start made the call start the source with its setting."""

    def call_failed(self, domain: str, service: str, data: dict) -> None:
        """After a sent call failed (the base has already re-applied the source)."""

    def sent_in_order(self, row: Any, value: Any, calls: tuple) -> None:
        """After a row marked ``in_order`` had its calls sent one after another and the last returned: ``calls``
        are the ``(domain, service, data, role)`` that went, in order. Not called when the chain stopped early."""

    def chain_ended(self, why: str) -> None:
        """A write the declaration names in ``chain_enders`` sent a call: a running power-on chain ends (``why``)."""

    # -- lifetime --------------------------------------------------------------------------------
    async def stop(self) -> None:
        """When the accessory stops."""

    # -- helpers for a unit's own timer and tasks ------------------------------------------------
    @staticmethod
    def _unavailable(state: Any) -> bool:
        """No state, or the state ``unavailable``: the only "No Response"."""
        return state is None or state.state == "unavailable"

    def _cancel_timer(self) -> None:
        """Cancel the unit's ``timer`` (an ``async_call_later`` canceller), when one is set."""
        if getattr(self, "timer", None) is not None:
            self.timer()
            self.timer = None

    @staticmethod
    async def _cancel_tasks(*tasks: Any) -> None:
        """At stop: cancel the tasks still running and wait until each has ended (an error they end with is not
        raised here)."""
        tasks = [task for task in tasks if task is not None]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
