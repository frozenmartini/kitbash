"""The Light type's stored options, as the device builder stores a component's (the engine's ``_add_part_options``).

Pure.
"""

from __future__ import annotations

from typing import Any

from ...const import CONF_BRIGHTNESS, CONF_LIGHT, CONF_OMIT, CONF_POWER, CONF_SOURCE_ENTITIES
from ...device import component_options
from ...model import ModelError
from .parts import PART_DOMAINS, is_light, new_draft
from .rules import PARTS, POWER_DOMAINS


def encode(ctx: Any, draft: dict[str, Any]) -> dict[str, Any]:
    """The light's options.

    A light entity: today's, unchanged by its page 2, which stores nothing. ``omit: ["brightness"]``
    needs ``dimmable`` False, which neither ``parts.new_draft`` nor that page sets, so a light saves ``omit: []``; the expression is today's, copied.

    A power switch: ``power``, one key per part whose switch is on holding its entity, ``source_entities`` (the power,
    then each stored part's entity) and ``omit: []``. A part switched off stores nothing."""
    opts = draft["options"]
    if is_light(draft):
        options = {CONF_LIGHT: draft["entity"], CONF_OMIT: ["brightness"] if opts.get("dimmable") is False else []}
        return component_options(draft["kind"], options)
    parts = {part: draft["sources"][part] for part in PARTS if opts.get(part) and draft["sources"].get(part)}
    options = {CONF_POWER: draft["entity"], **parts, CONF_SOURCE_ENTITIES: [draft["entity"], *parts.values()],
               CONF_OMIT: []}
    return component_options(draft["kind"], options)


def main(options: dict[str, Any]) -> str | None:
    """The light's own entity, read from its stored options: the ``light``, else the ``power``."""
    return options.get(CONF_LIGHT) or options.get(CONF_POWER)


def _refused(why: str) -> ModelError:
    return ModelError("device_no_configure", why)


def _entity(value: Any, *, light: bool) -> bool:
    """A stored entity id of a light entity (``light``) or of anything but one (the power's)."""
    return isinstance(value, str) and "." in value and (value.split(".", 1)[0] == "light") is light


def decode(ctx: Any, options: dict[str, Any], sources: list[str]) -> dict[str, Any]:
    """A saved Light's draft keys: what ``parts.new_draft`` gives for the device as it is
    today, then the saved picks over it. Never writes into ``options``.

    A ``light`` entity: ``new_draft`` alone (its page stores nothing). A power switch: each of the four parts is on
    with its stored entity when the options hold its key, off otherwise (an off part keeps the entity ``new_draft``
    found for it, as a part switched off on the page does); ``dimmable`` follows the Brightness switch (``pages.apply``).
    A stored part whose entity is gone (``ctx.gone``) is on with its entity empty and listed in ``gone``.

    Refuses (``device_no_configure``) options holding a key ``encode`` never writes, both ``light`` and ``power`` or
    neither, an ``omit`` that is not ``[]`` or a ``value_mappings`` that is not ``{}`` (``encode`` always writes both, so
    one absent refuses too), an entity of the wrong kind (a power not a switch or input_boolean, a part not a number or
    input_number: what the pickers offer), or ``source_entities`` other than ``encode`` writes."""
    if options.get(CONF_OMIT) != [] or options.get("value_mappings") != {}:
        raise _refused("omit or value_mappings is not what the Light stores")
    if (CONF_LIGHT in options) == (CONF_POWER in options):
        raise _refused("a Light stores a light or a power, one of them")
    entity = main(options)
    if CONF_LIGHT in options:
        if set(options) - {CONF_LIGHT, CONF_OMIT, "value_mappings"} or not _entity(entity, light=True):
            raise _refused("not a light entity's options")
        return new_draft(ctx, entity, sources)
    if set(options) - {CONF_POWER, *PARTS, CONF_SOURCE_ENTITIES, CONF_OMIT, "value_mappings"} or not _entity(
            entity, light=False):
        raise _refused("not a power switch's options")
    stored = {part: options[part] for part in PARTS if part in options}
    if not all(isinstance(value, str) and value for value in stored.values()):
        raise _refused("a part holds no entity")
    if entity.split(".", 1)[0] not in POWER_DOMAINS or not all(  # only what the pickers offer
            value.split(".", 1)[0] in PART_DOMAINS for value in stored.values()):
        raise _refused("an entity its picker never offers")
    if options.get(CONF_SOURCE_ENTITIES) != [entity, *stored.values()]:
        raise _refused("source_entities is not what the Light stores")
    draft = new_draft(ctx, entity, sources)
    picked = dict(draft.get("sources") or {})
    gone = []
    for part in PARTS:
        if part not in stored:
            continue
        if ctx.gone(stored[part]):
            picked[part] = None
            gone.append(part)
        else:
            picked[part] = stored[part]
    switches = {part: part in stored for part in PARTS}
    draft = {**draft, "sources": picked, "options": {**switches, "dimmable": switches[CONF_BRIGHTNESS]}}
    return {**draft, "gone": gone} if gone else draft
