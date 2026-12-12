"""The Fan type's runtime build: what setup reads from Home Assistant for a saved
``fan`` part, then ``parts.build``. ``engine/registry.py`` finds this module by the ``TYPE.setup`` convention.

Pure at import: the Home Assistant reads (``sources.fan_info`` and friends) are imported inside ``build``
(``contract.py``) and handed to ``parts.build`` with ``hass`` bound, as setup did before.
"""

from __future__ import annotations

from functools import partial

from .parts import build as build_fan


def build(hass, name: str, options: dict):
    """The fan model for a saved ``fan`` part (``options`` as setup cleaned them, ``component_options``)."""
    from ...sources import fan_info, light_info, mode_options, number_info, select_info

    return build_fan(
        name,
        options,
        fan_info=partial(fan_info, hass),
        light_info=partial(light_info, hass),
        number_info=partial(number_info, hass),
        select_info=partial(select_info, hass),
        mode_options=partial(mode_options, hass),
    )
