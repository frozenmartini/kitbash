"""The Thermostat type's stored options.

Pure.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from ...const import (
    CONF_COOLING,
    CONF_EACH_MODE,
    CONF_HEATING,
    CONF_LEVELS,
    CONF_MODE_SELECTS,
    CONF_OMIT,
    CONF_SETPOINT,
    CONF_SETPOINT_MORE,
    CONF_TEMPERATURE,
    CONF_THERMOSTAT,
)
from ...control import parse_mode_spec
from ...device import component_options
from ...model import ModelError
from ...tiles import ICON_THERMOSTAT
from .dial import dial_kind
from .parts import (
    HUMIDITY,
    HUMIDITY_TARGET,
    HVAC_MODE,
    LEVELS,
    MODE_KEYS,
    PARTS,
    TWO_DIALS,
    mode_values,
    new_draft,
    switch_power,
)


def spec_select(source: str | None, spec: str) -> str | None:
    """The other mode select (or, on a power switch, the Extra command's entity) a mode spec names, if any."""
    try:
        return parse_mode_spec(spec, str(source or "climate.").split(".", 1)[0]).select
    except ValueError:
        return None


def encode(ctx: Any, draft: dict[str, Any]) -> dict[str, Any]:
    """A thermostat's stored options, as page 2's Next leaves the draft: each part with its entity, the parts switched
    off omitted (else the climate would fill them) and the Auto range too unless Auto is two markers; every mode as
    picked (``picked_modes_only``), the other entities the picks name (``mode_selects``), the
    dial placed at Add and each mode's target (``each_mode``), and the Level knob's source (``levels``) when Auto is
    levels. Never ``setpoint_more``: the target is one number."""
    sources, opts, values_of = draft["sources"], draft["options"], draft["values"]
    each = values_of.get(CONF_EACH_MODE) or {}
    auto = (each.get("auto") or {}).get("target")
    options: dict[str, Any] = {CONF_OMIT: []}
    climate = draft.get("climate")
    if climate and climate in sources.values():
        options[CONF_THERMOSTAT] = climate  # its hvac_action drives what the thermostat is doing
    for part, switch in PARTS.items():
        if (switch is not None and not opts.get(switch)) or (
                part in (CONF_HEATING, CONF_COOLING) and auto != TWO_DIALS):
            options[CONF_OMIT].append(part)
        elif sources.get(part):
            options[part] = sources[part]
    values = mode_values(draft)
    if specs := {mode: str(values[mode]) for mode in MODE_KEYS if values.get(mode) is not None}:
        options["picked_modes_only"] = True
        options.update({f"mode_{mode}": spec for mode, spec in specs.items()})
        named = [spec_select(sources.get(HVAC_MODE), spec) for spec in specs.values()]
        if selects := [eid for eid in dict.fromkeys(named) if eid]:
            options[CONF_MODE_SELECTS] = selects
    if each:
        options[CONF_EACH_MODE] = each
    if auto == LEVELS and (knob := draft.get("knob")) and knob.get("on"):
        options[CONF_LEVELS] = knob["entity_id"]
    return component_options(ICON_THERMOSTAT, options)


# --- a saved Thermostat turned back into its page-2 draft ---

# Keys an older entry may hold that the Thermostat tolerates and never reads: ``setpoint_more``, the further target
# numbers saved before the target became one number. ``decode`` neither refuses nor compares them, and the engine reads
# no entity in them, so one that is disabled does not lock the accessory.
IGNORED_KEYS = frozenset({CONF_SETPOINT_MORE})
# Every key ``encode`` can write; the modes' targets ``pages.each_mode`` writes; and ``IGNORED_KEYS``.
STORED_KEYS = frozenset({CONF_OMIT, "value_mappings", CONF_THERMOSTAT, *PARTS, *IGNORED_KEYS, "picked_modes_only",
                         *(f"mode_{mode}" for mode in MODE_KEYS), CONF_MODE_SELECTS, CONF_EACH_MODE, CONF_LEVELS})
EACH_TARGETS = {"heat": ("dial",), "cool": ("dial",), "auto": ("dial", LEVELS, TWO_DIALS)}


def main(options: dict[str, Any]) -> str | None:
    """The thermostat's own entity, read from its stored options: its climate (``thermostat``), else its mode source
    (``hvac_mode``: a mode select or a power switch)."""
    return options.get(CONF_THERMOSTAT) or options.get(HVAC_MODE)


class _AsPicked:
    """``ctx`` with ``picked`` set to one entity: what ``parts.new_draft`` reads of page 1's pick."""

    def __init__(self, ctx: Any, picked: str | None) -> None:
        self._ctx, self.picked = ctx, picked

    def __getattr__(self, name: str) -> Any:
        return getattr(self._ctx, name)


def _refused(why: str) -> ModelError:
    return ModelError("device_no_configure", why)


def _entity(value: Any) -> bool:
    return isinstance(value, str) and "." in value


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _stored_specs(options: dict[str, Any]) -> dict[str, str]:
    """The stored mode specs, once the options are a shape ``encode`` writes: only its keys, ``omit`` a list,
    ``value_mappings`` empty, ``picked_modes_only``, a climate or a mode source, entity ids where it writes them, at
    least one mode, each spec in the grammar of its source, and ``each_mode`` as page 2 places it (a placed dial with
    its lowest and highest, a target for each mode picked and only those, no limit, low or high of a mode's own)."""
    if set(options) - STORED_KEYS:
        raise _refused("a key the Thermostat never stores")
    if not isinstance(options.get(CONF_OMIT), list) or options.get("value_mappings") != {}:
        raise _refused("omit or value_mappings is not what the Thermostat stores")
    if options.get("picked_modes_only") is not True:
        raise _refused("no picked_modes_only")
    if not _entity(main(options)):
        raise _refused("neither thermostat nor hvac_mode")
    if not all(_entity(options[key]) for key in (CONF_THERMOSTAT, *PARTS, CONF_LEVELS) if key in options):
        raise _refused("a part holds no entity")
    specs = {mode: options[f"mode_{mode}"] for mode in MODE_KEYS if f"mode_{mode}" in options}
    domain = str(options.get(HVAC_MODE) or "").split(".", 1)[0]
    if not specs or not all(isinstance(spec, str) and spec for spec in specs.values()):
        raise _refused("no mode picked")
    try:
        for spec in specs.values():
            parse_mode_spec(spec, domain)
    except ValueError as err:
        raise _refused("a mode spec its source cannot send") from err
    each = options.get(CONF_EACH_MODE)
    if not isinstance(each, dict) or set(each) - {"dial", *EACH_TARGETS}:
        raise _refused("each_mode is not what page 2 stores")
    if "dial" in each:
        dial = each["dial"]
        if (not isinstance(dial, dict) or set(dial) != {"low", "high", "placed"} or dial["placed"] is not True
                or not _number(dial["low"]) or not _number(dial["high"])):
            raise _refused("a dial not placed at Add")
    for mode, targets in EACH_TARGETS.items():
        if (mode in each) != (mode in specs):
            raise _refused("each_mode does not follow the modes picked")
        if mode in each and (not isinstance(each[mode], dict) or set(each[mode]) != {"target"}
                             or each[mode]["target"] not in targets):
            raise _refused("a mode's limit, low or high")
    return specs


def decode(ctx: Any, options: dict[str, Any], sources: list[str]) -> dict[str, Any]:
    """A saved Thermostat's draft keys: the device as page 1 reads it today
    (``parts.new_draft``: its ``climate``, ``shape``, ``inventory``, ``hidden``, ``knob``, ``auto_kind``), then the saved
    picks over it, so that ``encode`` of the result gives the options back. Never writes into ``options``.

    - ``sources``: each part the options hold, with its entity; a part they omit keeps what ``new_draft`` matched (its
      switch off); a part they neither hold nor omit is absent.
    - ``values``: ``hvac_mode`` the mode source and each stored row's spec (a row stored empty stays empty), on a
      power switch with the ``entities`` map ``pages.apply`` writes; ``each_mode`` as stored. A stored
      ``setpoint_more`` is dropped: the entry loads with its first target only.
    - ``knob``: today's, its switch on exactly when the options hold ``levels`` on its source; ``options``: humidity
      and ``auto_range`` as ``pages.apply`` leaves them; ``rings`` empty.
    - ``kept_dial``, with a stored dial: ``low``, ``high``, ``targets`` (``[the Target]``, as stored) and ``kind``
      (``dial.dial_kind`` of the saved Heat and Cool rows).
    - ``gone`` (``ctx.gone``), only when not empty: ``"target"`` (the Target, its field left empty), ``"now"``
      (Current temperature, left empty), ``"mode"`` (a row's Extra command, dropped, the
      row keeping its first pick; a row today's device hides is dropped), ``"auto"`` (Heat to or Cool to: both
      dropped), ``"levels"`` (the knob's source: today's knob, its switch off), ``"humidity"`` (humidity off).
      With anything gone, a knob today's device no longer gives on ``levels`` opens as today's, its switch off.

    Refuses (``device_no_configure``) options ``encode`` never writes (``_stored_specs``, and any whose ``encode``
    from the draft differs from them less ``setpoint_more``), with nothing gone a ``levels`` today's device gives no
    knob on, with nothing gone a stored mode row today's device hides, and a drawn row whose stored pick, or on a power
    switch whose Extra command, today's dropdown does not offer (which also covers a select beside the power that the
    Extra command list offers only through a page-1 pick)."""
    saved = _stored_specs(options)
    specs = dict(saved)
    omit = options[CONF_OMIT]
    # Read as if the saved own entity had been picked on page 1: a power switch found only by that pick (e.g. a heater
    # whose integration names its power "Switch") is the power again, and its Level knob with it.
    draft = new_draft(_AsPicked(ctx, main(options)), main(options), sources)
    today = draft.get("knob")
    off = {**today, "on": False} if today else None
    hidden = set(draft.get("hidden") or ())
    picked = dict(draft.get("sources") or {})
    for part in PARTS:
        if part in options:
            picked[part] = options[part]
        elif part not in omit:
            picked.pop(part, None)
    source = options.get(HVAC_MODE)
    power = switch_power(source)
    each = deepcopy(options[CONF_EACH_MODE])
    values: dict[str, Any] = {CONF_EACH_MODE: each}
    levels = options.get(CONF_LEVELS)
    humidity = HUMIDITY not in omit and HUMIDITY_TARGET not in omit
    auto_range = (each.get("auto") or {}).get("target") == TWO_DIALS

    def hvac() -> dict[str, Any]:
        return {"entity_id": source, **specs, **({"entities": {mode: source for mode in specs}} if power else {})}

    stored = {**draft, "sources": dict(picked), "values": {**values, HVAC_MODE: hvac()},
              "options": {"humidity": humidity, "auto_range": auto_range},
              "knob": {"entity_id": levels, "on": True} if levels else off}
    # An entry saved with several targets holds ``setpoint_more``, which ``encode`` never writes: compared without it.
    if encode(ctx, stored) != {key: value for key, value in options.items() if key not in IGNORED_KEYS}:
        raise _refused("not what the Thermostat's page 2 stores")
    gone: list[str] = []

    def lost(name: str) -> None:
        if name not in gone:
            gone.append(name)

    for part, ring in ((CONF_SETPOINT, "target"), (CONF_TEMPERATURE, "now")):
        if part in options and ctx.gone(options[part]):
            picked.pop(part, None)
            lost(ring)
    if any(ctx.gone(options[part]) for part in (CONF_HEATING, CONF_COOLING) if part in options):
        picked.pop(CONF_HEATING, None)
        picked.pop(CONF_COOLING, None)
        auto_range = False
        lost("auto")
        if "auto" in hidden:
            specs.pop("auto", None)
    for part in (HUMIDITY, HUMIDITY_TARGET):
        if part in options and ctx.gone(options[part]):
            picked.pop(part, None)
            humidity = False
            lost("humidity")
    for mode, spec in saved.items():
        if (other := spec_select(source, spec)) and ctx.gone(other):
            lost("mode")
            first = spec.partition("|")[0]
            if mode in hidden or not first or "=" in first:
                specs.pop(mode, None)
            elif mode in specs:
                specs[mode] = first
    if levels and ctx.gone(levels):
        lost("levels")
        knob = off
    elif levels and today and today["entity_id"] == levels:
        knob = {**today, "on": True}
    elif levels and gone:
        knob = off
    elif levels:
        raise _refused("today's device gives no Level knob on the stored levels")
    else:
        knob = off
    if not gone and hidden & specs.keys():
        raise _refused("a mode row today's device hides")
    from .pages import mode_suggested

    firsts = draft["inventory"].get("first")
    extras = {line["value"] for line in draft["inventory"].get("extra") or ()}
    for mode, spec in specs.items():  # a drawn row's pick its dropdowns would not offer
        value, command = mode_suggested(source, spec, power)
        if mode not in hidden and firsts is not None and (
                value not in {line["value"] for line in firsts} or (power and command is not None
                                                                    and command not in extras)):
            raise _refused("a stored mode the page would not offer")
    result = {**draft, "sources": picked, "values": {**values, HVAC_MODE: hvac()}, "knob": knob,
              "options": {"humidity": humidity, "auto_range": auto_range}, "rings": []}
    if dial := each.get("dial"):
        result["kept_dial"] = {"low": dial["low"], "high": dial["high"],
                               "targets": [options.get(CONF_SETPOINT)],
                               "kind": dial_kind(saved.get("heat"), saved.get("cool"))}
    if gone:
        result["gone"] = gone
    return result


def _placed(options: Any) -> tuple[Any, Any] | None:
    each = options.get(CONF_EACH_MODE) if isinstance(options, dict) else None
    dial = each.get("dial") if isinstance(each, dict) else None
    return (dial.get("low"), dial.get("high")) if isinstance(dial, dict) and dial.get("placed") is True else None


def readd(saved: dict[str, Any], new: dict[str, Any]) -> bool:
    """Whether storing the options ``new`` over ``saved`` needs the device added again in Home: both hold
    a placed dial (``each_mode.dial``) and its lowest or highest moved, or one holds a placed dial and the other none
    (the range moves between the placed one and the target's own). Pure."""
    old, now = _placed(saved), _placed(new)
    if (old is None) != (now is None):
        return True
    return old is not None and now is not None and (old[0] != now[0] or old[1] != now[1])
