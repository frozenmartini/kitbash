"""The Thermostat's behaviour units: state the accessory keeps between reads and writes.

Each subclasses the pure ``homekit/units.py`` ``Unit`` and reaches Home Assistant only through its host (the
generic accessory: ``host.hass``, ``host.model``, ``host._read_role``, ``host._published``, ``host._put``). The write
side: the mode unit's ``allow`` vetoes a repeated mode and its ``wrote`` records the mode sent; the level unit's
``wrote`` keeps the index a handle write, or entering Auto as levels, lands on.

Pure: nothing here imports Home Assistant or HAP-python.
"""

from __future__ import annotations

from ...homekit.declaration import Joint
from ...homekit.units import Unit
from . import rules


class CapabilityReload(Unit):
    """A climate that changed its modes or limits rebuilds the entry, as HA's bridge reloads on them; once.

    ``extended_hap.py:44, 281-282, 323-333`` at ``1ba329c``."""

    scheduled = False

    def skip(self, entity_id, state):
        if self.scheduled or not rules.capabilities_changed(self.host.model, entity_id, state.attributes):
            return False
        self.scheduled = True
        self.host.hass.config_entries.async_schedule_reload(self.host.entry_id)
        return True


class ModeSent(Unit):
    """The last mode written to the source, until its state shows it: a repeat is skipped only then.

    ``extended_hap.py:46, 283-284, 519-535`` at ``1ba329c``."""

    sent = None

    def before_reads(self, entity_id):
        if self.sent is not None and self.host._read_role(self.role) == self.sent:
            self.sent = None

    def _mine(self, row):
        return not isinstance(row, Joint) and row.role == self.role

    def allow(self, row, value):
        """The Home app resends the mode it shows when the temperature is only viewed: skip a repeat, but not
        while another mode we sent has yet to show (HA's state lags our own call; ``:521-525``)."""
        if not self._mine(row):
            return True
        target = int(value)
        return target != self.host._read_role(self.role) or self.sent not in (None, target)

    def wrote(self, row, value):
        if self._mine(row):
            self.sent = int(value)


class LevelIndex(Unit):
    """Auto as levels: the level index the handles show, set at the seed and by each state of
    the level number, which moves both handles.

    ``extended_hap.py:48, 124-131, 344-346, 367-376, 442-453`` at ``1ba329c``."""

    index = None

    @classmethod
    def build(cls, host, role, source, units, driver):
        unit = super().build(host, role, source, units, driver)
        if host.model.levels:
            index = unit.live_index()
            unit.index = 0 if index is None else index
        return unit

    def live_index(self):
        """The level the number's live state is at, or ``None`` (no state, or a state that is not a level)."""
        return rules.live_level(self.host.model.levels, self.host.hass.states.get)

    def seed(self, row):
        """A handle's first value: its side of the current level's pair."""
        levels = self.host.model.levels
        if not levels:
            return row.seed
        heating, cooling = levels.handles(self.index)
        return heating if row.char == rules.HEATING else cooling

    def after_reads(self, entity_id):
        levels = self.host.model.levels
        index = self.live_index() if levels else None
        if index is None:
            return
        self.index = index
        for name, value, source, check in rules.handle_pushes(levels, index, levels.entity_id):
            self.host._put(self.host._published(name), value, source, check)

    def wrote(self, row, value):
        """A handle write keeps the level it lands on (``_set_level``, ``:448-449``); entering Auto as levels
        keeps the number's live level (``_entered`` through ``_push_level``, ``:409-411, 371-377``)."""
        levels = self.host.model.levels
        if not levels:
            return
        if isinstance(row, Joint):
            self.index = rules.level_index(levels, value, self.index)
        elif row.char == rules.MODE:
            target = self.host.model.targets.get(int(value))
            index = self.live_index() if target is not None and target.kind == "levels" else None
            if index is not None:
                self.index = index
