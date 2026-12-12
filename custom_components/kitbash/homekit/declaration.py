"""A type's HomeKit shape as pure data: services, their characteristics in iid order, and the batch rules.

No Home Assistant or HAP-python import, so the tests import it and every ``types/<id>/homekit.py`` beside it.
Names are strings; ``homekit/generic.py`` resolves them: characteristic and service names against
``homekit/catalogue.py`` (``category`` as a key of its ``CATEGORIES``), ``attr``/``writer``/``validator`` as the
accessory's own attribute or method names, and ``source``/``needs``/``present_if``/``props`` as attributes of the
model. A rule a type keeps to itself is a *type function*: a callable from the type's own pure module, held in the
field (``read``, ``valid_values``, ``props``, ``seed``, ``off_grid``, ``derive``, ``depends``, ``extra_parts``,
``write``, ``Joint.write``). The generic calls it with plain values and
pushes or sends what it returns (a write rule returns a ``Written``); every such field defaults to the fan and
light behaviour.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Binding kinds: how a row is read from Home Assistant and how a write is planned (``control.plan_write``).
# ``RULE``: read (and written) by the type's own functions, not by a kind's rule.
ON_OFF, PERCENT, CHOICE, FLAG, BEHAVIOUR, RULE = "on_off", "percent", "choice", "flag", "behaviour", "rule"


@dataclass(frozen=True)
class Row:
    """One characteristic of a service, bound to one model source.

    - ``source``: the model attribute holding the entity id, or a source object with ``.entity_id``; when the
      attribute is a mapping, the row's source is its entry for ``role``. Empty: the row has no source of its own
      (a computed seed, or ``derive``), is always published (``needs`` still applies), never read and no part.
    - ``role``: the options role (value mappings, ``_call``'s ``role``, the recovery part's role).
    - ``attr``: the accessory attribute the characteristic is bound to (``None`` when the row is absent);
      ``writer``: the name the row's own writer is bound at, or ``None``; ``level_writer``: the name a writer
      of the source's own level (no percentage conversion) is bound at.
    - ``needs``: a model attribute that must be truthy for the row to be published; ``present_if``: a model
      attribute that also publishes the row when its source is absent (it is then never read and has no part).
    - ``standby``: the role whose on state gates pushes (HA's "speed not updated while off").
      ``standby_push``: whether ``standby`` gates pushes (``False``: it does not).
    - ``zero_off``: the role turned off when this row is written "off" (zero, or a value with no plan).
    - ``seed``: the value before the first read; ``"max"`` is the ``props`` maximum; a type function
      ``(model) -> value`` computes it. ``owner``: the role of the behaviour unit that gives the seed (its
      ``seed`` hook) and owns a ``BEHAVIOUR`` row's write; ``None`` is the row's own role, asked for the seed of
      a ``BEHAVIOUR`` row only (a ``write`` rule's ``owner`` is found the same way for any row).
    - ``props``: a source attribute holding the characteristic's HAP properties, or a type function
      ``(model, role, mapping) -> dict | None`` (``mapping``: the role's value mapping for its entity).
    - ``valid_values``: a type function ``(model) -> {label: value}`` narrowing the characteristic's values; the
      characteristic is first set to an allowed value (the seed when it is one), since HAP-python revalidates the
      current value as it narrows.
    - ``off_grid``: a type function ``(model) -> place | None``; when it gives ``place``, the seed is set as given
      and every read is pushed as ``place(value)`` without HAP-python's snap to ``minStep`` counted from 0, which
      would move a value on a grid counted from ``minValue`` (notified only when it changed).
    - ``read``: a type function ``(model, row, state, scalar, mapping, states) -> value | None`` that reads the row
      instead of its kind's rule (``scalar()``: the base's scalar of the state; ``states``: a live-state getter).
    - ``derive``: a type function ``(model, values, states) -> value`` for a row with no source: computed after
      the reads from the service's values by characteristic name, and pushed with the update's entity as its
      source. ``depends`` (names, or a type function ``(model) -> names``) and ``inactive`` (names) are its
      recovery ``depends`` and ``inactive`` sources.
    - ``write``: a type function ``(model, value, *, row, shown, properties, states, read, mapping, owner) ->
      Written | None`` that writes the row instead of its kind's plan, at its place in the batch (``shown`` and
      ``properties``: the service's characteristic values and properties by name, now; ``states``: a live-state
      getter; ``read(role)``: the live read of the first published row with ``role``; ``mapping(entity_id,
      role)``: a value mapping; ``owner``: the row's owner unit, or ``None``). ``None`` writes nothing.
    - ``attribute``: the state attribute the row reads on a ``native`` domain (every domain when ``native`` is
      empty; others read the state); ``scale``: an entity's own attribute read as a percentage of it;
      ``recovery_attribute``: the domains whose recovery part reads ``attribute``.
    - ``recovery``, ``numeric``, ``validator``: the row's recovery part (which decides whether a push is taken and
      when the row answers "No Response").
    """

    char: str
    kind: str
    source: str
    role: str
    attr: str | None = None
    writer: str | None = None
    needs: str | None = None
    standby: str | None = None
    zero_off: str | None = None
    seed: Any = 0
    props: Any = None
    attribute: str | None = None
    scale: float | None = None
    native: tuple = ()
    recovery_attribute: tuple = ()
    recovery: bool = True
    numeric: bool = False
    validator: str | None = None
    standby_push: bool = True
    level_writer: str | None = None
    present_if: str | None = None
    owner: str | None = None
    valid_values: Any = None
    off_grid: Any = None
    read: Any = None
    derive: Any = None
    depends: Any = ()
    inactive: tuple = ()
    write: Any = None


@dataclass(frozen=True)
class Joint:
    """A step of ``Declaration.order`` that writes several rows together: when any of ``chars`` is in the batch,
    ``write`` (a type function, called as ``Row.write`` with the written values by name as ``value``; ``owner`` is
    the unit with role ``owner``) runs once, at the step's place. The rows its ``Written.taken`` names are not
    written again at their own place."""

    chars: tuple
    write: Any
    owner: str | None = None


@dataclass(frozen=True)
class Written:
    """What a type's write rule does: ``calls`` ``(domain, service, data, role)`` sent in order, then ``pushes``
    ``(characteristic name, value, source, check)`` set as given on the written service (``check=False``: notified
    even when unchanged), after ``trace`` lines ``(format, *args)``; ``taken``: a ``Joint``'s rows not written
    again. ``pushes`` may be a function giving them, called once the calls are sent and the units have heard
    ``wrote``, so a push that reads the state sees what the calls left. ``in_order``: the calls are to be sent one
    after another, each awaited before the next (a power switch's pick with an Extra command); read by the
    sender. ``held``: a ``Joint``'s characteristics held until their own entity reports; ``None`` (the default) holds
    every one written in the batch. A rule that sends nothing to a written characteristic's own entity leaves it out,
    so a later read of that entity still reaches it."""

    calls: tuple | list = ()
    pushes: Any = ()
    trace: tuple | list = ()
    taken: tuple = ()
    in_order: bool = False
    held: tuple | None = None


@dataclass(frozen=True)
class Part:
    """A recovery part with no row of its own (``Declaration.extra_parts``): ``chars`` are characteristic names of
    published rows."""

    entity_id: str
    role: str
    chars: tuple


@dataclass(frozen=True)
class ServiceDecl:
    """One HAP service: its catalogue name, rows in iid order, and where the accessory binds it.

    The first row is the service's head (its required characteristic); ``head`` names another characteristic as
    the batch's head for ``off_wins`` (the first row when ``None``); ``uid`` names the role whose entity
    is the service's unique id, and ``unique_id`` gives one literally instead. ``name_chars``: the name
    characteristics, each set to the model's name (``None``: the catalogue's ``NAME_CHARS``). The service asks
    HAP-python for its name characteristics, then the optional rows in row order; the required ones come in
    HAP-python's own order. ``attr`` and ``setter`` are the accessory attributes the service and its batch setter
    are bound at.
    """

    service: str
    rows: tuple
    primary: bool = False
    uid: str = ""
    attr: str | None = None
    setter: str | None = None
    unique_id: str | None = None
    name_chars: tuple | None = None
    head: str | None = None


@dataclass(frozen=True)
class Declaration:
    """A type: its services and the rules one controller batch follows.

    - ``off_wins``: the head written off drops every other row of the batch (HA's way: the rest would turn it on
      again).
    - ``order``: the order a batch's rows are planned in (characteristic names, or a ``Joint``; rows it does not
      name follow in row order);
      ``push_order``: the order a state push reads them in.
    - ``folds``: ``((host domain, host service), (domain, service), key)``: a host call to the same entity
      also carries ``key`` from the other call.
    - ``behaviours``: behaviour units, ``(unit, role, attr)``: ``unit`` is a ``homekit/units.py`` ``Unit``
      subclass, or the name of one in ``homekit/behaviours.py``'s ``UNITS``; built before the services over the
      ``role``'s source and bound at ``attr``; ``refuse``: model attributes that must be empty.
    - ``merge``: one batch's calls to one entity merge (the same call) and an Off drops the entity's earlier
      calls; ``False`` sends every planned call as planned.
    - ``starts``: ``((host domain, host service), char, key)``: a host call also carries ``key`` from the
      write of row ``char`` in the same batch when that row's entity is the host's, and the host call is
      dropped when that write carries no ``key`` (the source has nothing to start at).
    - ``info_model``: the information service's model (``type_id`` when ``None``).
    - ``extra_parts``: a type function ``(model) -> (Part, ...)``, recovery parts with no row of their own, after
      the rows' parts.
    - ``reread``: any source update re-reads every row from its own entity's live state (an update of one source
      can change another row's read).
    - ``gather``: seconds a service's writes are merged for, the timer restarted by each, before they go as one
      batch (HA's Light, ``CHANGE_COALESCE_TIME_WINDOW``); ``0`` sends each write at once.
    - ``newest_wins``: groups of characteristic names of which only the group written last survives a ``gather``
      window: a write holding a name of one group drops the waiting names of the other groups (a write holding
      names of several keeps them all, and the type's write rule chooses). Empty: every write is merged.
    - ``chain_enders``: characteristic names whose write, when it sends a call, ends a running power-on chain: the
      in-order send stops before its next call and the units hear ``chain_ended`` (a device that starts its own
      mode when that value is set).
    """

    type_id: str
    category: str
    services: tuple
    off_wins: bool = False
    order: tuple = ()
    push_order: tuple = ()
    folds: tuple = ()
    behaviours: tuple = ()
    service_count: int = 1
    refuse: tuple = ()
    info_model: str | None = None
    merge: bool = True
    starts: tuple = ()
    extra_parts: Any = None
    reread: bool = False
    gather: float = 0
    newest_wins: tuple = ()
    chain_enders: tuple = ()
