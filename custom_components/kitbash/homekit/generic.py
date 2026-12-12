"""GenericAccessory: one accessory class for every type, driven by the type's declaration.

``type_for(model)`` (``types/__init__.py``) finds the declaration (``types/<id>/homekit.py``). The class builds
the services and characteristics in the rows' order, so the instance ids follow it; reads Home Assistant one
rule per binding kind through the base's ``_state_on``, ``_scalar`` and ``_swing_value``; plans a controller
batch with ``control.plan_write``; and sends every call through the base's ``_call``, so a scalar source keeps
``ScalarControl.service``. A rule the type keeps to itself is a function the declaration holds (``read``,
``props``, ``seed``, ``valid_values``, ``off_grid``, ``derive``, ``extra_parts``): it is called with plain values
and its result pushed. Behaviour units (``Unit`` subclasses, ``homekit/units.py``, named by the declaration's
``behaviours``) join at fixed points: ``attach``, ``seed``, ``before_apply``, ``after_apply``, ``skip``,
``before_reads``, ``after_reads``, ``fault``, ``allow``, ``wrote``, ``before_call``, ``native_start``, ``behave``,
``call_failed``, ``sent_in_order``, ``chain_ended``, ``stop``. Each is a no-op for a type that names none.

Every write is sent at once (HA's bridge's way): a characteristic whose write sends a call is held
until its own entity reports (``recovery.hold_written``), a type with ``gather`` merges its writes for that long
into one batch, and a ``chain_enders`` row's call ends a running power-on chain.

Every helper is a method: the tests lift this class by AST, where nothing at module level but the imports'
names and literal constants exists.
"""

from __future__ import annotations

import asyncio
from functools import partial
from typing import Any

from homeassistant.core import State, callback
from homeassistant.helpers.event import async_call_later

from ..control import NUMBER_DOMAINS, oscillate_to_flag, plan_level, plan_write, speed_to_percentage
from ..hap import KitbashAccessory
from ..model import ModelError
from ..recovery import RecoveryPart, RecoverySpec, readable
from ..recovery_bindings import mode_preset_valid, speed_valid
from ..types import type_for
from . import catalogue
from .behaviours import UNITS
from .declaration import BEHAVIOUR, CHOICE, FLAG, ON_OFF, PERCENT


class GenericAccessory(KitbashAccessory):
    """A type's accessory, built and run from its declaration."""

    def __init__(self, hass, driver, model, entry_id, trace=None):
        declaration = type_for(model)
        if declaration is None:
            raise TypeError(f"no type declares a {type(model).__name__}")
        for name in declaration.refuse:
            if getattr(model, name, None):
                raise ModelError("unsupported_accessory", "Add each peer as a separate accessory")
        super().__init__(hass, driver, model.name, entry_id, declaration.info_model or declaration.type_id,
                         catalogue.CATEGORIES[declaration.category], model.entity_ids, trace)
        self.model = model
        self.declaration = declaration
        self.slots: list[tuple] = []  # (service declaration, row, characteristic), in iid order
        self.attach(driver)
        for service_decl in declaration.services:
            self._build_service(service_decl)
        # The rows a state push reads, in ``push_order``, sorted once: the published shape never changes after build.
        order = declaration.push_order
        self._push_slots = [slot for slot in (sorted(self.slots, key=lambda slot: order.index(slot[1].char)
                                                     if slot[1].char in order else len(order)) if order else self.slots)
                            if slot[1].kind != BEHAVIOUR]
        self._derived_slots = [slot for slot in self.slots if slot[1].derive is not None]
        self._seed()

    # -- build ---------------------------------------------------------------------------------
    def _build_service(self, service_decl) -> None:
        """One service and its present rows; binds the old test surface (``attr``, ``writer``, ``setter``)."""
        spec = catalogue.SERVICES[service_decl.service]
        for row in service_decl.rows:
            if row.attr:
                setattr(self, row.attr, None)
        if service_decl.attr:
            setattr(self, service_decl.attr, None)
        rows = [row for row in service_decl.rows if self._present(row)]
        if not rows or rows[0].char not in spec["required"]:
            return
        optional = [row.char for row in rows if row.char not in spec["required"]]
        names = catalogue.NAME_CHARS if service_decl.name_chars is None else service_decl.name_chars
        uid = (service_decl.unique_id if service_decl.unique_id is not None
               else next((self._entity(row) for row in rows if row.role == service_decl.uid), None))
        service = self.add_preload_service(service_decl.service, [*names, *optional], unique_id=uid)
        if service_decl.primary:
            service.is_primary_service = True
        for name in names:
            service.configure_char(name, value=self.model.name)
        for row in rows:
            props = self._props(row)
            seed = self._first_value(row, props)
            keywords: dict[str, Any] = {"properties": props} if props else {}
            values = row.valid_values(self.model) if row.valid_values is not None else None
            if values:
                # Prime the enum before narrowing it: HAP-python revalidates the current value as it narrows.
                allowed = tuple(values.values())
                if seed not in allowed:
                    seed = allowed[0]
                service.get_characteristic(row.char).set_value(seed, should_notify=False)
                keywords["valid_values"] = values
            place = row.off_grid(self.model) if row.off_grid is not None else None
            char = service.configure_char(row.char, **keywords, **({} if place else {"value": seed}))
            if place:
                char.value = seed  # as given: HAP-python's set_value would snap it to a grid counted from 0
            self.slots.append((service_decl, row, char))
            if row.attr:
                setattr(self, row.attr, char)
            if row.writer:
                setattr(self, row.writer, partial(self._write_row, row))
            if row.level_writer:
                setattr(self, row.level_writer, partial(self._write_level, row))
        setter = partial(self._set_service, service_decl, service)
        if service_decl.attr:
            setattr(self, service_decl.attr, service)
        if service_decl.setter:
            setattr(self, service_decl.setter, setter)
        service.setter_callback = setter

    def _source(self, row) -> Any:
        """The model's source for a row: an entity id, a source object with ``.entity_id``, or ``None``. A mapping
        attribute gives its entry for the row's role; a row with no ``source`` has none."""
        if not row.source:
            return None
        source = getattr(self.model, row.source, None)
        return source.get(row.role) if isinstance(source, dict) else source

    def _entity(self, row) -> str | None:
        source = self._source(row)
        return source if source is None or isinstance(source, str) else source.entity_id

    def _present(self, row) -> bool:
        """Published: ``needs`` holds, and the row has its source, or ``present_if`` holds, or it has no source."""
        if row.needs is not None and not getattr(self.model, row.needs, None):
            return False
        return (not row.source or self._entity(row) is not None
                or row.present_if is not None and bool(getattr(self.model, row.present_if, None)))

    def _props(self, row) -> dict | None:
        if not row.props:
            return None
        if callable(row.props):
            entity = self._entity(row)
            props = row.props(self.model, row.role, self._mapping(entity, row.role) if entity else {})
            return dict(props) if props else None
        return dict(getattr(self._source(row), row.props))

    def _first_value(self, row, props: dict | None) -> Any:
        """A row's seed: the properties' maximum for ``"max"``, its unit's for a unit-owned row, else ``seed`` (a
        type function computes it)."""
        if row.seed == "max":
            return props["maxValue"]
        if row.kind == BEHAVIOUR or row.owner is not None:
            return self.behaviour_seed(row)
        return row.seed(self.model) if callable(row.seed) else row.seed

    def _published(self, name: str) -> Any:
        """The characteristic of the first published row named ``name``, or ``None``."""
        return next((char for _, row, char in self.slots if row.char == name), None)

    def _role_source(self, role: str) -> Any:
        """The source of the first declared row with ``role``, published or not (``attach`` runs before the build)."""
        return next((self._source(row) for decl in self.declaration.services for row in decl.rows
                     if row.role == role), None)

    def _role_entity(self, role: str) -> str | None:
        """The entity of the first published row with ``role``."""
        return next((self._entity(row) for _, row, _ in self.slots if row.role == role), None)

    # -- HA -> HomeKit -------------------------------------------------------------------------
    @callback
    def _apply_state(self, entity_id: str, state: State | None) -> None:
        self.before_apply(entity_id)
        super()._apply_state(entity_id, state)
        self.after_apply(entity_id)

    @callback
    def _update_from_state(self, entity_id: str, state: State) -> None:
        """A unit may skip the update; else the rows bound to ``entity_id`` are read from ``state`` (with
        ``reread``: every row from its own entity's live state), then the derived rows are pushed."""
        if self.skip(entity_id, state):
            return
        self.before_reads(entity_id)
        reread = self.declaration.reread
        for service_decl, row, char in self._push_slots:
            entity = self._entity(row)
            if entity is None or not reread and entity != entity_id:
                continue
            if row.standby is not None and row.standby_push and not self._standing(row.standby, entity_id, state):
                continue
            value = self._read_live(service_decl, row) if reread else self._read(service_decl, row, state)
            if value is not None:
                place = row.off_grid(self.model) if row.off_grid is not None else None
                if place:
                    self._put(char, place(value), entity)
                else:
                    self._push(char, value, entity)
        self.after_reads(entity_id)
        for _, row, char in self._derived_slots:
            values = {other.display_name: other.value for other in char.service.characteristics}
            self._push(char, row.derive(self.model, values, self.hass.states.get), entity_id)

    def _read_live(self, service_decl, row) -> Any:
        """The row read from its entity's live state; ``None`` while that is not readable (``recovery.readable``)."""
        entity = self._entity(row)
        state = self.hass.states.get(entity) if entity else None
        if not readable(state):
            return None
        return self._read(service_decl, row, state)

    def _read_role(self, role: str) -> Any:
        """The live read of the first published row with ``role`` (a unit's and a type rule's ``read``)."""
        slot = next(((decl, row) for decl, row, _ in self.slots if row.role == role), None)
        return None if slot is None else self._read_live(*slot)

    def _put(self, char, value: Any, source: str, check: bool = True) -> None:
        """Set a value as given, as ``_push`` does but without HAP-python's snap to ``minStep`` from 0, which moves
        a value on a grid counted from ``minValue``. ``check=False`` is a write's own push-back: it is notified
        even when unchanged, as the controller redraws whatever it moved. ``None`` (a characteristic this model
        does not publish) does nothing, as for ``_push``."""
        if char is None:
            return
        recovery = getattr(self, "_recovery", None)
        if check and recovery is not None and not recovery.accepts_push(char, source):
            return
        old = char.value
        if value != old or not check:
            char.value = value
            char.notify()
        if recovery is not None:
            recovery.remember(char)
        if self.trace.enabled:  # the hot path: off, no name and no fields are built
            name = f"{char.service.display_name}.{char.display_name}"
            self.trace.event("push", char=name, old=old, new=value, source=source, unchanged=value == old)

    def _standing(self, role: str, entity_id: str, state: State) -> bool:
        """Whether the ``role``'s entity is on: this state when it is the same entity, else the live one (an
        unreadable one, ``recovery.readable``, is not on)."""
        held = self._role_entity(role)
        current = state if held == entity_id else self.hass.states.get(held) if held else None
        return readable(current) and self._state_on(current, role)

    def _raw(self, row, state: State) -> Any:
        """The row's raw value: its ``attribute`` on a ``native`` domain (every domain when empty), else the state."""
        domain = state.entity_id.split(".", 1)[0]
        if row.attribute and (not row.native or domain in row.native):
            return state.attributes.get(row.attribute)
        return state.state

    def _read(self, service_decl, row, state: State) -> Any:
        """One rule per binding kind, or the row's own ``read``; ``None`` leaves the characteristic as it is."""
        if row.read is not None:
            return row.read(self.model, row, state, partial(self._scalar, state, row.role),
                            self._mapping(state.entity_id, row.role), self.hass.states.get)
        source = self._source(row)
        if row.kind == ON_OFF:
            on = self._state_on(state, row.role)
            return int(on) if catalogue.SERVICES[service_decl.service]["wire"].get(row.char) == "int" else on
        if row.kind == PERCENT:
            raw = self._raw(row, state)
            if isinstance(source, str):  # the entity's own attribute, a percentage of ``scale``
                return None if raw is None else max(1, round(float(raw) * 100 / row.scale))
            return speed_to_percentage(source, raw)
        if row.kind == CHOICE:
            if source.domain in NUMBER_DOMAINS:  # a number's option is a value: compare as numbers
                try:
                    return int(float(self._scalar(state, row.role)) == float(source.auto))
                except (TypeError, ValueError):
                    return 0
            return int(self._raw(row, state) == source.auto)
        if row.kind == FLAG:
            return self._swing_value(state, source, self._raw(row, state), row.role)
        return None

    # -- HomeKit -> HA -------------------------------------------------------------------------
    @callback
    def _set_service(self, service_decl, service, values: dict[str, Any]) -> None:
        """One controller batch on one service, sent at once; with the declaration's ``gather`` (seconds), merged
        with the service's other writes until that long has passed with none (HA's Light), then sent as one."""
        self._record_write(service, values)
        if self.declaration.gather:
            self._gather(service_decl, values)
            return
        self._dispatch(self._batch(service_decl, values))

    def _batch(self, service_decl, values: dict[str, Any]) -> list[tuple]:
        """A batch's writes: Off wins (the rest is dropped, HA's way), then the declared order (a ``Joint`` step
        takes the written values of its rows that the batch holds)."""
        rows = {row.char: row for decl, row, _ in self.slots if decl is service_decl}
        order = self.declaration.order
        head = service_decl.head or service_decl.rows[0].char
        off = self.declaration.off_wins and head in values and not values[head]

        def kept(name) -> bool:
            return name in values and name in rows and (not off or name == head)

        writes: list[tuple] = []
        for step in (*order, *(name for name in rows if name not in order)):
            if isinstance(step, str):
                if kept(step):
                    writes.append((rows[step], values[step]))
            elif written := {name: values[name] for name in step.chars if kept(name)}:
                writes.append((step, written))
        return writes

    def _gather(self, service_decl, values: dict[str, Any]) -> None:
        """Merge a write into the service's gathered values and restart its timer (``gather`` seconds); a write of a
        ``newest_wins`` group first drops the waiting names of the other groups. Keyed by the declaration's identity:
        a frozen ``ServiceDecl`` hashes every row, and two equal ones are still two services."""
        gathered = self.__dict__.setdefault("_gathered", {})
        timers = self.__dict__.setdefault("_gather_timers", {})
        key = id(service_decl)
        waiting = gathered.setdefault(key, {})
        groups = self.declaration.newest_wins
        for index, group in enumerate(groups):  # the newest group wins: the others' waiting names are dropped
            if any(name in values for name in group):
                for other in groups[:index] + groups[index + 1:]:
                    for name in other:
                        waiting.pop(name, None)
        waiting.update(values)
        if (cancel := timers.pop(key, None)) is not None:
            cancel()
        timers[key] = async_call_later(self.hass, self.declaration.gather, partial(self._gathered_send, service_decl))

    @callback
    def _gathered_send(self, service_decl, _now: Any) -> None:
        """The gather timer fired: the merged values go as one batch."""
        self.__dict__.get("_gather_timers", {}).pop(id(service_decl), None)
        values = self.__dict__.get("_gathered", {}).pop(id(service_decl), None)
        if values:
            self._dispatch(self._batch(service_decl, values))

    @callback
    def _write_row(self, row, value: Any) -> None:
        """One row written alone (the row's ``writer``)."""
        self._dispatch([(row, value)])

    @callback
    def _write_level(self, row, target: Any) -> None:
        """The row's source written at one of its own levels, as it is (the ``level_writer``: no conversion)."""
        source = self._source(row)
        self._send(plan_level(source.domain, source.entity_id, target, row.role))

    def _plan(self, row, value: Any) -> list[tuple]:
        """A row's write as ``[(domain, service, data, role)]``; a value that means off turns ``zero_off`` off."""
        source, entity = self._source(row), self._entity(row)
        reads: dict[str, Any] = {} if isinstance(source, str) else {"source": source}
        if row.kind == FLAG:
            reads["mapping"] = self._mapping(entity, row.role)
        elif row.kind == CHOICE:
            state = self.hass.states.get(entity)
            reads["current"] = state.attributes.get("percentage") if state else None
            value = source.auto if value == 1 else source.manual
        plan = plan_write(row.kind, value, entity, row.role, **reads)
        if not plan and row.zero_off is not None:
            return self._off(row.zero_off)
        return plan

    def _off(self, role: str) -> list[tuple]:
        head = next(row for _, row, _ in self.slots if row.role == role and row.kind == ON_OFF)
        return plan_write(ON_OFF, False, self._entity(head), head.role)

    def _dispatch(self, writes: list[tuple]) -> None:
        """Plan each ``(row, value)`` no unit vetoes (``allow``), apply ``starts``, then send in order. A behaviour
        row's write, a type rule's (``write``, a ``Joint``) run at their place in the batch; no call merges across
        them. A row whose write sends a call is held just before the first send (``_sending``). Every unit hears
        ``wrote`` once a row's calls are sent."""
        planned = [(row, value, None if row.write is not None or row.kind == BEHAVIOUR else self._plan(row, value))
                   for row, value in writes if self.allow(row, value)]
        started = self._start(planned)
        run: list[tuple] = []
        sent: list[tuple] = []
        taken: set = set()
        for row, value, plan in (*planned, (None, None, None)):
            if row is not None and getattr(row, "char", None) in taken:
                continue
            if plan is not None:
                run.extend(plan)
                sent.append((row, value, bool(plan)))
                continue
            calls = self._coalesce(run, started)
            if calls:
                names = tuple(done.char for done, _, made in sent if made)
                self._sending(names, names)
            for call, folded in calls:
                self._send(call, folded)
            for done, done_value, _ in sent:
                self.wrote(done, done_value)
            run, sent = [], []
            if row is None:
                continue
            if row.write is not None:
                taken.update(self._write_rule(row, value))
            else:
                self.behave(row, value)
                self.wrote(row, value)

    def _write_rule(self, step, value: Any) -> tuple:
        """A row (or ``Joint``) written by its type's rule: its trace lines, its calls and ``wrote`` (``wrote``
        first when the calls go as a chain), then its pushes on the same service (a function giving them is
        called only then). Returns the rows it took."""
        if getattr(step, "chars", None) is None:
            char = next(char for _, row, char in self.slots if row is step)
        else:  # a Joint: its first written row's service
            char = self._published(next(iter(value)))
        owner = self._owner(step)
        chars = char.service.characteristics
        written = step.write(self.model, value, row=step, shown={other.display_name: other.value for other in chars},
                             properties={other.display_name: dict(other.properties) for other in chars},
                             states=self.hass.states.get, read=self._read_role, mapping=self._mapping, owner=owner)
        if written is None:
            return ()
        for line in written.trace:
            self.trace(*line)
        calls = [(domain, service, dict(data), call_role) for domain, service, data, call_role in written.calls]
        if calls:
            joint = getattr(step, "chars", None) is not None
            names = (step.char,) if not joint else tuple(value) if written.held is None else tuple(written.held)
            self._sending(names, tuple(written.taken) if getattr(step, "chars", None) is not None else names)
        if written.in_order or self._chain_running(step):
            # ``wrote`` first: a chain that finishes inside the tap (eager task, calls that never suspend) must not
            # have its repeat ended by its own tap's ``wrote``. An unmarked write of a row whose chain is still
            # running (Off during a power-on) waits its turn behind the call in flight and supersedes the chain.
            self.wrote(step, value)
            self._send_in_order(step, value, calls)
        else:
            for call in calls:
                self._send(call)
            self.wrote(step, value)
        by_name = {other.display_name: other for other in chars}
        for name, pushed, source, check in (written.pushes() if callable(written.pushes) else written.pushes):
            self._put(by_name.get(name), pushed, source, check=check)
        return tuple(written.taken)

    def _start(self, planned: list[tuple]) -> set:
        """``starts``: a host call carries ``key`` from another row's write to its entity, or is dropped when that
        write carries none; the other row's own call that carried it to that entity then goes (one call starts the
        source at its setting: no staging swallows a second one any more). Returns the ``id`` of each
        carrying host call's data."""
        started: set = set()
        for host, char, key in self.declaration.starts:
            for _, _, plan in planned:
                for call in list(plan or ()):
                    if tuple(call[:2]) != tuple(host):
                        continue
                    entity = call[2].get("entity_id")
                    other = next((later for row, _, later in planned if getattr(row, "char", None) == char
                                  and later is not None
                                  and self._entity(row) == entity), None)
                    if other is None:
                        continue
                    carried = next((item[2][key] for item in other if key in item[2]), None)
                    if carried is None:
                        plan.remove(call)
                    else:
                        call[2][key] = carried
                        started.add(id(call[2]))
                        other[:] = [item for item in other
                                    if not (key in item[2] and item[2].get("entity_id") == entity)]
        return started

    def _coalesce(self, plan: list[tuple], started: set = frozenset()) -> list[list]:
        """With ``merge``: Off wins per entity, the same call to one entity merges, and a fold copies a field into
        its host call. Without it every call goes as planned. The flag is whether the call starts its source."""
        out: list[list] = []
        for domain, service, data, role in plan:
            if not self.declaration.merge:
                out.append([(domain, service, dict(data), role), id(data) in started])
                continue
            entity = data.get("entity_id")
            mine = [entry for entry in out if entry[0][2].get("entity_id") == entity]
            if any(entry[0][1] == "turn_off" for entry in mine):
                continue
            if service == "turn_off":
                out = [entry for entry in out if all(entry is not other for other in mine)]
            else:
                same = next((entry for entry in mine if entry[0][:2] == (domain, service)), None)
                if same is not None:
                    same[0][2].update(data)
                    continue
                for entry in mine:
                    for host, other, key in self.declaration.folds:
                        if entry[0][:2] == tuple(host) and (domain, service) == tuple(other) and key in data:
                            entry[0][2][key] = data[key]
                            entry[1] = True
            out.append([(domain, service, dict(data), role), id(data) in started])
        return out

    def _sending(self, names: tuple, enders: tuple) -> None:
        """The characteristics ``names`` are about to send a call: each is held until its own entity reports or the
        call fails (``recovery.hold_written``). One of ``enders`` that the declaration names in ``chain_enders``
        ends a running power-on chain (``_end_chain``); a ``Joint`` passes only the rows it took."""
        if (recovery := getattr(self, "_recovery", None)) is not None:
            for name in names:
                if (char := self._published(name)) is not None:
                    recovery.hold_written(char)
        if any(name in self.declaration.chain_enders for name in enders):
            self._end_chain("temperature")

    def _end_chain(self, why: str) -> None:
        """End a running power-on chain: the in-order send stops before its next call (the call in flight, the power
        included, is never stopped) and the units hear ``chain_ended`` (the repeat ends)."""
        chain = getattr(self, "_in_order_task", None)
        if chain is not None and not chain.done():
            self._in_order_end = (getattr(self, "_in_order_gen", 0), why)
        self.chain_ended(why)

    @callback
    def _send(self, call: tuple, folded: bool = False) -> Any:
        """One call, after the units' ``before_call`` (or ``native_start``); returns what ``_call`` returns."""
        if folded:
            self.native_start(call)
        else:
            self.before_call(call)
        domain, service, data, role = call
        return self._call(domain, service, data, role=role)

    # -- the in-order send: a marked row's calls one after another, each awaited ------------
    # ``_in_order_gen`` counts the chains started; a chain stops when it is no longer the newest. The newest chain's
    # task is kept for ``stop``. A chain is never cancelled by a tap: cancelling would cancel the service call it
    # awaits, and a power-on already running must finish.
    def _chain_running(self, step) -> bool:
        """Whether ``step``'s own chain is still sending (a write of the row then goes in order behind it)."""
        chain = getattr(self, "_in_order_task", None)
        return getattr(self, "_in_order_step", None) is step and chain is not None and not chain.done()

    def _send_in_order(self, step, value: Any, calls: list) -> None:
        """Start the chain for a marked row, after the chain before it (two never send in the same instant)."""
        self._in_order_gen = gen = getattr(self, "_in_order_gen", 0) + 1
        self._in_order_step = step
        previous = getattr(self, "_in_order_task", None)
        self.trace.event("in_order", calls=len(calls), gen=gen)
        self._in_order_task = self.hass.async_create_task(self._in_order(step, value, calls, gen, previous),
                                                          eager_start=True)

    async def _in_order(self, step, value: Any, calls: list, gen: int, previous: Any) -> None:
        """Send ``calls`` in order, each awaited; stop at a failed or dropped call, when a newer chain started, or,
        before any call after the first (the tap itself is always sent), when the chain was ended (``_end_chain``)
        or an entity of the next call reads ``unavailable`` (``why`` traced). Then the units hear
        ``sent_in_order`` with the calls that went."""
        if previous is not None and not previous.done():
            await previous
        sent: list = []

        def stopped(why: str) -> None:
            self.trace.event("in_order_stopped", why=why, sent=len(sent), of=len(calls), gen=gen)

        def ended() -> str | None:
            end = getattr(self, "_in_order_end", None)
            return end[1] if end is not None and end[0] == gen else None

        recovery = getattr(self, "_recovery", None)
        for index, call in enumerate(calls):
            if self._in_order_gen != gen:
                return stopped("newer tap")
            if index:
                if (why := ended()) is not None:
                    return stopped(why)
                entity_id = call[2].get("entity_id")
                if recovery is not None and isinstance(entity_id, str) and recovery.unavailable(entity_id):
                    return stopped("unavailable")
            result = self._send(call)
            if result is False:
                return stopped("dropped")
            done = await asyncio.shield(result)
            if not done:
                return stopped("failed")
            sent.append(call)
        if self._in_order_gen != gen:
            return stopped("newer tap")
        if (why := ended()) is not None:
            return stopped(why)
        self.sent_in_order(step, value, tuple(sent))

    async def _async_call(self, domain: str, service: str, data: dict[str, Any]) -> bool:
        done = await super()._async_call(domain, service, data)
        if not done:
            self.call_failed(domain, service, data)
        return done

    # -- recovery ------------------------------------------------------------------------------
    def recovery_spec(self) -> RecoverySpec:
        """One part per published row with ``recovery`` and a source, from the row's flags; then the declaration's
        ``extra_parts``; and a derived row's ``depends`` and ``inactive``."""
        parts = []
        for _, row, char in self.slots:
            if not row.recovery:
                continue
            entity = self._entity(row)
            if entity is None:  # published by ``present_if``: nothing to recover
                continue
            keywords: dict[str, Any] = {"numeric": row.numeric}
            if row.attribute and entity.split(".", 1)[0] in row.recovery_attribute:
                keywords["attribute"] = row.attribute
            if row.validator:
                keywords["validator"] = getattr(self, row.validator)(row)
            parts.append(RecoveryPart(entity, row.role, (char,), **keywords))
        for part in (self.declaration.extra_parts(self.model) if self.declaration.extra_parts is not None else ()):
            parts.append(RecoveryPart(part.entity_id, part.role, tuple(self._published(name) for name in part.chars)))
        depends, inactive = [], []
        for _, row, char in self._derived_slots:
            names = row.depends(self.model) if callable(row.depends) else row.depends
            depends.append((char, tuple(self._published(name) for name in names)))
            gates = tuple(gate for name in row.inactive if (gate := self._published(name)) is not None)
            if gates:
                inactive.append((char, gates))
        return RecoverySpec(tuple(parts), depends=tuple(depends), inactive=tuple(inactive))

    def _valid_live(self, row) -> Any:
        """A part is valid while the row's live read gives a value (whatever state the recovery holds)."""
        service_decl = next(decl for decl, other, _ in self.slots if other is row)
        return lambda state: self._read_live(service_decl, row) is not None

    def _valid_speed(self, row) -> Any:
        """A speed part is valid when its percentage, or its select or number state, maps to a speed."""
        return speed_valid(self._source(row))

    def _valid_mode(self, row) -> Any:
        """A fan's own presets need a known preset (or the fan simply on); other mode sources take any state."""
        return mode_preset_valid if self._source(row).domain == "fan" else None

    def _valid_swing(self, row) -> Any:
        """An oscillate part is valid when the source's own value maps to oscillating or not.

        A switch, ``input_boolean`` or fan with its Off/On picked is valid iff its read, which follows the picks,
        is not ``None`` (picks swapped, the old rule read nothing and held every write). Every other source
        keeps the old rule, so a select picked A/C stays ready at an unpicked option.
        """
        source, role = self._source(row), row.role

        def valid(state) -> bool:
            mapping = self._mapping(source.entity_id, role)
            if source.domain in ("switch", "input_boolean", "fan") and "off" in mapping and "on" in mapping:
                return self._swing_value(state, source, self._raw(row, state), role) is not None
            return (source.domain != "fan" or type(state.attributes.get("oscillating")) is bool) and (
                self._control(state, role).is_on(state.state) is not None if mapping
                else oscillate_to_flag(source, self._raw(row, state)) is not None)

        return valid

    def characteristic_fault(self, iid: int | None) -> bool:
        return super().characteristic_fault(iid) or self.fault(iid)

    # -- behaviour hooks: each a no-op when the declaration names no behaviours ------------------
    # The units (``homekit/units.py``) are called in the declaration's order; none is named here.
    def attach(self, driver) -> None:
        """Build the declaration's ``behaviours`` and bind each at its ``attr``; runs before the services (the
        direction seed reads the live direction) and the first read. A unit is a ``Unit`` subclass or a name in ``UNITS``."""
        self._units: list = []
        for unit, role, attr in self.declaration.behaviours:
            cls = UNITS.get(unit) if isinstance(unit, str) else unit
            if cls is None:
                raise TypeError(f"no behaviour unit {unit!r}")
            built = cls.build(self, role, self._role_source(role), list(self._units), driver)
            self._units.append(built)
            setattr(self, attr, built)

    def _each_unit(self) -> list:
        """The built units in the declaration's order (none before ``attach``)."""
        return getattr(self, "_units", [])

    def _owner(self, row) -> Any:
        """The unit that owns a row or a ``Joint``: the first whose role is its ``owner`` (else a row's role), or
        ``None``."""
        role = row.owner if row.owner is not None else getattr(row, "role", None)
        return None if role is None else next((unit for unit in self._each_unit() if unit.role == role), None)

    def behaviour_seed(self, row) -> Any:
        """A behaviour-owned row's first value: its unit's ``seed``, else the row's (a type function is called)."""
        owner = self._owner(row)
        seed = row.seed if owner is None else owner.seed(row)
        return seed(self.model) if callable(seed) else seed

    def before_apply(self, entity_id: str) -> None:
        """Before a state is applied."""
        for unit in self._each_unit():
            unit.before_apply(entity_id)

    def after_apply(self, entity_id: str) -> None:
        """After a state is applied."""
        for unit in self._each_unit():
            unit.after_apply(entity_id)

    def skip(self, entity_id: str, state: State) -> bool:
        """Whether this state push reads no row: any unit says so (every unit is asked)."""
        return any([unit.skip(entity_id, state) for unit in self._each_unit()])

    def before_reads(self, entity_id: str) -> None:
        """After ``skip``, before the rows are read."""
        for unit in self._each_unit():
            unit.before_reads(entity_id)

    def after_reads(self, entity_id: str) -> None:
        """After the rows are read, before a derived row is pushed."""
        for unit in self._each_unit():
            unit.after_reads(entity_id)

    def fault(self, iid: int | None) -> bool:
        """A unit's "No Response" for ``iid``."""
        return any(unit.fault(iid) for unit in self._each_unit())

    def allow(self, row, value: Any) -> bool:
        """Whether a row's write is planned: no unit vetoes it (every unit is asked)."""
        return all([unit.allow(row, value) for unit in self._each_unit()])

    def wrote(self, row, value: Any) -> None:
        """After a row's calls are sent."""
        for unit in self._each_unit():
            unit.wrote(row, value)

    def before_call(self, call: tuple) -> None:
        """Just before a planned call is sent (after the batch's earlier calls)."""
        for unit in self._each_unit():
            unit.before_call(call)

    def native_start(self, call: tuple) -> None:
        """Instead of ``before_call``, when a start made the call start the source with its setting."""
        for unit in self._each_unit():
            unit.native_start(call)

    def behave(self, row, value: Any) -> None:
        """A behaviour-owned row's write, at its place in the batch: its unit takes it."""
        if (owner := self._owner(row)) is not None:
            owner.behave(row, value)

    def call_failed(self, domain: str, service: str, data: dict[str, Any]) -> None:
        """After a planned call failed (the base has already re-applied the source)."""
        for unit in self._each_unit():
            unit.call_failed(domain, service, data)

    def sent_in_order(self, step, value: Any, calls: tuple) -> None:
        """After a marked row's calls all went, one after another, and the last returned."""
        for unit in self._each_unit():
            unit.sent_in_order(step, value, calls)

    def chain_ended(self, why: str) -> None:
        """A write ended the power-on chain (``_end_chain``)."""
        for unit in self._each_unit():
            unit.chain_ended(why)

    async def stop(self) -> None:
        for cancel in self.__dict__.pop("_gather_timers", {}).values():
            cancel()
        self.__dict__.pop("_gathered", None)
        for unit in self._each_unit():
            await unit.stop()
        chain = getattr(self, "_in_order_task", None)
        if chain is not None and not chain.done():
            chain.cancel()
            try:
                await chain
            except asyncio.CancelledError:
                pass
        await super().stop()
