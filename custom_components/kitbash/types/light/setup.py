"""The Light type's runtime build: what setup reads from Home Assistant for a saved
``light`` part, then ``parts.build``. ``engine/registry.py`` finds this module by the ``TYPE.setup`` convention.

Pure at import: the Home Assistant read (``sources.light_info``) is imported inside ``build`` (``contract.py``), so a
flow test that loads a stubbed ``kitbash.sources`` is met at call time.
"""

from __future__ import annotations

from ...const import CONF_LIGHT, CONF_POWER
from .parts import build as build_light
from .rules import PARTS


def build(hass, name: str, options: dict):
    """The light model for a saved ``light`` part (``options`` as setup cleaned them, ``component_options``); for a
    Light from a power switch, each saved part's number range too."""
    from ...sources import light_info, number_info

    numbers = None
    if not options.get(CONF_LIGHT) and options.get(CONF_POWER):
        numbers = {part: number_info(hass, options[part]) for part in PARTS if options.get(part)}
    return build_light(name, options, light=light_info(hass, options.get(CONF_LIGHT)), numbers=numbers)
