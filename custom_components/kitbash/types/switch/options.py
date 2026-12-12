"""The Switch type's stored options: the Outlet's (``power``, the source, with ``omit`` and ``value_mappings``
empty), ``decode`` the single-switch draft. A preset switch (Plan D) also stores ``option`` and ``off``
(``presets.py``); its ``power`` is a dropdown, a climate or a fan.

Pure.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from ...const import CONF_OFF, CONF_OMIT, CONF_OPTION, CONF_POWER, PRESET_DOMAINS
from ...device import component_options
from ...model import ModelError
from ..outlet.options import decode as _decode
from ..outlet.options import encode as _encode
from ..outlet.options import main  # noqa: F401  (the Outlet's)
from .presets import CLIMATE, FAN, NONE, domain, is_preset, offered


def encode(ctx: Any, draft: dict[str, Any]) -> dict[str, Any]:
    """The Outlet's options; a preset switch's also carry its option and its Off."""
    if not is_preset(draft):
        return _encode(ctx, draft)
    return component_options(draft["kind"], {CONF_POWER: draft["entity"], CONF_OPTION: draft["option"],
                                             CONF_OFF: deepcopy(draft.get("off")), CONF_OMIT: []})


def decode(ctx: Any, options: dict[str, Any], sources: list[str]) -> dict[str, Any]:
    """The Outlet's single-switch draft; a preset switch's with its ``option`` and ``off``, its one item keyed by the
    option. Its option is never checked against the list here (second read 3): one the source no longer offers, or an
    Off preset no longer offered, marks only this switch ``main_gone`` and ``withdrawn`` (D12, third read 13), so the
    rest of the device opens as normal. Refuses (``device_no_configure``) what ``encode`` never writes."""
    if CONF_OPTION not in options:
        return _decode(ctx, options, sources)
    entity, option, off = options.get(CONF_POWER), options.get(CONF_OPTION), options.get(CONF_OFF)
    if (set(options) != {CONF_POWER, CONF_OMIT, "value_mappings", CONF_OPTION, CONF_OFF} or options[CONF_OMIT] != []
            or options["value_mappings"] != {} or not isinstance(entity, str) or domain(entity) not in PRESET_DOMAINS
            or not isinstance(option, str) or not option or (domain(entity) == CLIMATE and option == NONE)
            or not _valid_off(entity, off)):
        raise ModelError("device_no_configure", "not a preset switch's options")
    keys = {"options": {}, "outlets": [{"entity": entity, "on": True, "option": option}], "more": [], "names": {},
            "option": option, "off": deepcopy(off)}
    if not offered(entity, ctx.attrs(entity), option, off):
        keys.update(main_gone=True, withdrawn=True)
    return keys


def _valid_off(entity: str, off: Any) -> bool:
    if not isinstance(off, dict):
        return False
    if set(off) == {"mode"}:
        return off["mode"] is True and domain(entity) == CLIMATE
    if set(off) == {"speed"}:
        return off["speed"] is True and domain(entity) == FAN
    return set(off) == {"preset"} and isinstance(off["preset"], str) and bool(off["preset"])
