"""Per-source availability, the pushes a tile takes and the tiles' last values, independent of HA imports."""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field, fields as dataclass_fields
from typing import Any

_LOGGER = logging.getLogger(__name__)


def finite(value: Any) -> bool:
    try:
        return math.isfinite(float(value))
    except (OverflowError, TypeError, ValueError):
        return False


def readable(state: Any) -> bool:
    """Whether a source's state is a reading: not missing, ``unknown`` or ``unavailable``, and on a ``number`` or
    ``input_number`` a finite value inside that entity's own ``min`` and ``max``. A number outside them (an Alexa
    device that reports 0 while off) is as unreadable as ``unknown``. A bound that is absent or not finite does not
    apply, nor do bounds that are not in order (``max`` at or below ``min``, as ``ScalarControl.from_attributes`` reads
    them); each bound has a slack of half the entity's ``step`` (1e-6 without one) for rounding."""
    if state is None or state.state in ("unknown", "unavailable"):
        return False
    if state.entity_id.split(".", 1)[0] not in ("number", "input_number"):
        return True
    if not finite(state.state):
        return False
    value, attrs = float(state.state), state.attributes
    step = attrs.get("step")
    slack = float(step) / 2 if finite(step) and float(step) > 0 else 1e-6
    low, high = attrs.get("min"), attrs.get("max")
    if finite(low) and finite(high) and float(high) <= float(low):
        return True
    return not (finite(low) and value < float(low) - slack or finite(high) and value > float(high) + slack)


@dataclass(eq=False)
class Part:
    entity_id: str
    role: str | None
    chars: list[Any] = field(default_factory=list)
    attribute: str | None = None
    numeric: bool = False
    validator: Any = None
    fault: bool = False


@dataclass(frozen=True)
class RecoveryPart:
    """One `SourceRecovery.bind` call as data: the keywords are `bind`'s and `Part`'s."""

    entity_id: str | None
    role: str | None
    chars: tuple = ()
    attribute: str | None = None
    numeric: bool = False
    validator: Any = None


@dataclass(frozen=True)
class RecoverySpec:
    """What an accessory's recovery binds: parts, then `(char, sources)` depends and inactives."""

    parts: tuple = ()
    depends: tuple = ()
    inactive: tuple = ()


class SourceRecovery:
    """Which control answers "No Response", which push a tile takes, and the tiles' last values.

    HA's HomeKit bridge's way: nothing is staged, timed or replayed; the accessory sends every
    write at once. A control answers "No Response" only while an entity of its parts is ``unavailable`` or missing
    (``fault``); an ``unknown`` or out-of-range reading keeps the last value (``accepts_push`` refuses it). A
    characteristic whose write sent a call is held (``hold_written``): no push reaches it until its own entity reports
    a change or its call fails (``release``), so a sibling entity's report cannot put the old value back.
    """

    def __init__(self, accessory: Any, storage: Any = None) -> None:
        self.accessory, self.storage = accessory, storage
        self.parts: list[Part] = []
        self.by_char: dict[Any, list[Part]] = {}
        self.inactive_sources: dict[Any, tuple] = {}
        self.held: dict[Any, frozenset] = {}
        self.stopped = False
        self.values: dict[str, Any] = {}

    def bind(self, entity_id: str | None, role: str | None, chars: tuple,
             **kwargs: Any) -> None:
        chars = tuple(char for char in chars if char is not None)
        if not entity_id or not chars:
            return
        part = Part(entity_id, role, list(chars), **kwargs)
        existing = next((p for p in self.parts if (p.entity_id, p.role, p.attribute, p.numeric, p.validator) == (
                          part.entity_id, part.role, part.attribute, part.numeric, part.validator)), None)
        if existing is not None:
            part = existing
            part.chars.extend(char for char in chars if char not in part.chars)
        else:
            self.parts.append(part)
        for char in chars:
            self.by_char.setdefault(char, []).append(part)

    def depend(self, char: Any, sources: tuple) -> None:
        if char is None:
            return
        for source in sources:
            for part in self.by_char.get(source, ()):
                if part not in self.by_char.setdefault(char, []):
                    self.by_char[char].append(part)

    def inactive(self, char: Any, sources: tuple) -> None:
        """A known off state needs no temperature, speed or threshold reading."""
        if char is not None:
            self.inactive_sources[char] = sources

    def apply(self, spec: RecoverySpec) -> None:
        """Run a spec's parts through `bind`, then its depends, then its inactives."""
        for part in spec.parts:
            # Every field by name, so a field added to RecoveryPart reaches `bind` (and `Part`) or fails loudly there.
            self.bind(**{f.name: getattr(part, f.name) for f in dataclass_fields(part)})
        for char, sources in spec.depends:
            self.depend(char, sources)
        for char, sources in spec.inactive:
            self.inactive(char, sources)

    def _parts_for(self, char: Any) -> list[Part]:
        sources = self.inactive_sources.get(char)
        if sources and all(source.value == 0 for source in sources):
            parts = [part for source in sources for part in self.by_char.get(source, ())]
            if all(self.ready(part) for part in parts):
                return parts
        return self.by_char.get(char, [])

    def unavailable(self, entity_id: str) -> bool:
        """No state, or the state ``unavailable``: the only cause of "No Response"."""
        state = self.accessory.hass.states.get(entity_id)
        return state is None or state.state == "unavailable"

    def live_available(self, entity_id: str) -> bool:
        state = self.accessory.hass.states.get(entity_id)
        if not readable(state):
            return False
        domain = entity_id.split(".", 1)[0]
        if domain == "select":
            return state.state in (state.attributes.get("options") or ())
        if domain in ("switch", "input_boolean", "binary_sensor", "light", "fan"):
            return state.state in ("on", "off")
        return True

    def ready(self, part: Part) -> bool:
        """Whether the part's entity gives a reading a push may take; otherwise the last value stays."""
        if not self.live_available(part.entity_id):
            return False
        state = self.accessory.hass.states.get(part.entity_id)
        if part.validator is not None:
            return bool(part.validator(state))
        if part.attribute is not None:
            value = state.attributes.get(part.attribute)
            return finite(value) if part.numeric else value is not None
        if part.numeric:
            return finite(self.accessory._scalar(state, part.role))
        return True

    def sync(self) -> None:
        """Each part's fault from its entity (``unavailable`` or missing), a warning when one rises, then save."""
        if self.stopped:
            return
        for part in self.parts:
            fault = self.unavailable(part.entity_id)
            if fault and not part.fault:
                _LOGGER.warning("%s: source %s (%s) is unavailable",
                                self.accessory.display_name, part.entity_id, part.role or "state")
            part.fault = fault
        self.save()

    def fault(self, char: Any) -> bool:
        """"No Response" for ``char``: an entity of its parts is ``unavailable`` or missing."""
        return any(self.unavailable(part.entity_id) for part in self._parts_for(char))

    def hold_written(self, char: Any) -> None:
        """A write of ``char`` sent a call: keep the tapped value until one of its own parts' entities reports a
        change or the call fails (``release``). A characteristic with no part is never held."""
        entities = frozenset(part.entity_id for part in self.by_char.get(char, ()))
        if not entities or self.stopped:
            return
        self.held[char] = entities
        self.values[str(self.accessory.iid_manager.get_iid(char))] = char.value
        self.save()

    def release(self, entity_id: Any) -> None:
        """``entity_id`` reported a change, or a call to it failed: every hold naming it ends."""
        for char in [char for char, entities in self.held.items() if entity_id in entities]:
            del self.held[char]

    def accepts_push(self, char: Any, source: str) -> bool:
        """Whether a push from ``source`` reaches ``char``: not stopped, not held, and every part ready."""
        if self.stopped or char in self.held:
            return False
        return all(self.ready(part) for part in self._parts_for(char))

    def remember(self, char: Any) -> None:
        if char in self.by_char:
            self.values[str(self.accessory.iid_manager.get_iid(char))] = char.value
            self.save()

    def save(self) -> None:
        if self.storage is not None:
            self.storage.update(self.values)

    def restore(self) -> None:
        """The tiles' last values; nothing is replayed (an older store's ``pending`` is ignored)."""
        if self.storage is None:
            return
        for char in self.by_char:
            key = str(self.accessory.iid_manager.get_iid(char))
            if key in self.storage.values:
                try:
                    char.set_value(self.storage.values[key], should_notify=False)
                    self.values[key] = char.value
                except (TypeError, ValueError):
                    pass

    async def stop(self) -> None:
        self.stopped = True
        self.held.clear()
        self.save()
        if self.storage is not None:
            await self.storage.async_flush()
