"""The Outlet type's stored options: ``power``, the source, with ``omit`` and ``value_mappings``
empty, as ``device.component_options`` writes a part's.

Pure.
"""

from __future__ import annotations

from typing import Any

from ...const import CONF_OMIT, CONF_POWER
from ...device import component_options
from ...model import ModelError
from .parts import DOMAINS


def encode(ctx: Any, draft: dict[str, Any]) -> dict[str, Any]:
    """The Outlet's options: its entity as ``power``."""
    return component_options(draft["kind"], {CONF_POWER: draft["entity"], CONF_OMIT: []})


def main(options: dict[str, Any]) -> str | None:
    """The Outlet's own entity, read from its stored options."""
    return options.get(CONF_POWER)


def decode(ctx: Any, options: dict[str, Any], sources: list[str]) -> dict[str, Any]:
    """A saved Outlet's draft keys, built here as the single-outlet draft: its one entity found and on, nothing picked
    in "More outlets", no name typed. Never ``parts.new_draft``, which lists a whole device on a device pick, and never
    the pick on page 1. Refuses (``device_no_configure``) options other than ``encode`` writes: a key besides
    ``power``, ``omit`` and ``value_mappings``, ``omit`` or ``value_mappings`` not empty, or a ``power`` not of
    ``parts.DOMAINS`` (a switch, an input_boolean, or a button, input_button, scene or script)."""
    entity = options.get(CONF_POWER)
    if (set(options) != {CONF_POWER, CONF_OMIT, "value_mappings"} or options[CONF_OMIT] != []
            or options["value_mappings"] != {} or not isinstance(entity, str)
            or entity.split(".", 1)[0] not in DOMAINS):
        raise ModelError("device_no_configure", "not an Outlet's options")
    return {"options": {}, "outlets": [{"entity": entity, "on": True}], "more": [], "names": {}}
