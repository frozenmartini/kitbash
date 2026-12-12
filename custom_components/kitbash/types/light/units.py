"""The Light's behaviour units: state a colour light's accessory keeps between reads.

Each subclasses the pure ``homekit/units.py`` ``Unit`` and reaches Home Assistant only through its host (the generic
accessory: ``host.hass``, ``host.model``, ``host.slots``, ``host._read_live``, ``host._standing``). Both act only for
a ``light`` entity with a colour mode (the model's ``modes``): a light with no colour mode, a number, a select and a
switch-powered Light keep today's behaviour. ``PowerOnReread`` acts only for a switch-powered Light.

Pure: nothing here imports Home Assistant or HAP-python.
"""

from __future__ import annotations

from typing import Any

from ...const import CONF_LIGHT
from ...homekit.units import Unit
from ...recovery import readable
from . import rules

# What a changed colour mode notifies, as HA's bridge does (``homekit/type_lights.py`` 275-276, 299-302, 317-318).
NOTIFIED = (rules.BRIGHTNESS, rules.HUE, rules.SATURATION, rules.COLOR_TEMPERATURE)
# The domains of a power switch (the one tuple ``parts.DOMAINS`` also reads for ``power``).
POWERS = rules.POWER_DOMAINS


def _colour_light(model: Any) -> bool:
    """A ``light`` entity with a colour mode (a switch-powered Light has none)."""
    return bool(getattr(model, "modes", ()))


class CapabilityReload(Unit):
    """A light whose colour modes or kelvin range differ from what the model was built with rebuilds the entry, as
    HA's bridge reloads on them (``homekit/accessories.py`` 667-693, ``type_lights.py`` 64-70); once, and never when
    the light's state before this one, or this one, is ``unavailable`` (an unreadable state never reaches ``skip``)."""

    scheduled = False
    after_unavailable = False

    def skip(self, entity_id, state):
        model = self.host.model
        if (self.scheduled or self.after_unavailable or not _colour_light(model) or entity_id != model.entity_id
                or not rules.capabilities_changed(model, state.attributes)):
            return False
        self.scheduled = True
        self.host.hass.config_entries.async_schedule_reload(self.host.entry_id)
        return True

    def after_apply(self, entity_id):
        """Remember whether the light's state just applied was ``unavailable`` (the next one's "old state")."""
        if entity_id == self.host.model.entity_id:
            self.after_unavailable = self._unavailable(self.host.hass.states.get(entity_id))


class ColourModeNotify(Unit):
    """The light's ``color_mode`` from the last read: when a read finds it changed, Brightness, Hue, Saturation and
    ColorTemperature (those published, and read this time) are notified even when their values did not change, as
    HA's bridge does (``type_lights.py`` 250-318)."""

    mode = None
    changed = False

    @classmethod
    def build(cls, host, role, source, units, driver):
        unit = super().build(host, role, source, units, driver)
        if _colour_light(host.model):
            unit.mode = unit._mode(host.model.entity_id)
        return unit

    def _mode(self, entity_id):
        state = self.host.hass.states.get(entity_id)
        return None if state is None else state.attributes.get("color_mode")

    def before_reads(self, entity_id):
        model = self.host.model
        self.changed = False
        if _colour_light(model) and entity_id == model.entity_id:
            mode = self._mode(entity_id)
            self.changed, self.mode = mode != self.mode, mode

    def after_reads(self, entity_id):
        if not self.changed:
            return
        self.changed = False
        host = self.host
        state = host.hass.states.get(entity_id)
        recovery = getattr(host, "_recovery", None)
        for service_decl, row, char in host.slots:
            if row.char not in NOTIFIED:
                continue
            if row.standby is not None and not host._standing(row.standby, entity_id, state):
                continue  # not read while the light is off
            if host._read_live(service_decl, row) is None:
                continue  # nothing read: the bridge sets nothing and notifies nothing
            if recovery is not None and not recovery.accepts_push(char, entity_id):
                continue  # held after a write, or not ready: what it shows was not read
            char.notify()


class PowerOnReread(Unit):
    """A Light from a power switch: when the power's state turns to ``on`` (it did not read ``on`` before), every
    published number is read again from its own entity's live state and pushed as any other read, so a number
    that is ``unknown`` or outside its range keeps the value shown, and a held value stays held. Nothing but On is
    pushed while the power reads off, so a number that changed meanwhile is shown only now. Any other Light does
    nothing here. The read is the normal one over the live state (``_part_state`` first), not ``_read_live``, whose raw
    state carries no ``brightness`` for a number."""

    powered = False
    was_on = False
    turned_on = False

    @classmethod
    def build(cls, host, role, source, units, driver):
        unit = super().build(host, role, source, units, driver)
        model = host.model
        unit.powered = bool(getattr(model, "bindings", None)) and model.entity_id.split(".", 1)[0] in POWERS
        if unit.powered:
            unit.was_on = unit._on(model.entity_id, host.hass.states.get(model.entity_id))
        return unit

    def _on(self, entity_id, state):
        return state is not None and self.host._standing(CONF_LIGHT, entity_id, state)

    def after_apply(self, entity_id):
        if self.powered and entity_id == self.host.model.entity_id:
            self.was_on = self._on(entity_id, self.host.hass.states.get(entity_id))

    def before_reads(self, entity_id):
        self.turned_on = False
        if self.powered and entity_id == self.host.model.entity_id:
            self.turned_on = not self.was_on and self._on(entity_id, self.host.hass.states.get(entity_id))

    def after_reads(self, entity_id):
        if not self.turned_on:
            return
        self.turned_on = False
        host = self.host
        state = host.hass.states.get(entity_id)
        for service_decl, row, char in host._push_slots:
            entity = host._entity(row)
            if row.char not in NOTIFIED or entity is None or entity == entity_id:
                continue
            if row.standby is not None and row.standby_push and not host._standing(row.standby, entity_id, state):
                continue
            live = host.hass.states.get(entity)
            if not readable(live):
                continue  # unknown or unavailable: the value shown stays
            # The state as the normal read sees it (``_part_state`` gives a number its ``brightness``).
            value = host._read(service_decl, row, host._part_state(entity, live))
            if value is None:
                continue  # outside its range: the value shown stays
            place = row.off_grid(host.model) if row.off_grid is not None else None
            if place:
                host._put(char, place(value), entity)
            else:
                host._push(char, value, entity)
