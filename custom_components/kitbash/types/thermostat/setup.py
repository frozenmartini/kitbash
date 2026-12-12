"""The Thermostat type's runtime build: what setup reads from Home Assistant for a
saved ``thermostat`` part, then ``parts.build`` (what ``extended.build_extended`` forwarded a thermostat to).
``engine/registry.py`` finds this module by the ``TYPE.setup`` convention.

Pure at import: the reads (``assembly.part_bindings``, ``sources.describe_entities``) are imported inside ``build``
(``contract.py``), so a flow test that loads a stubbed ``kitbash.sources`` is met at call time.
"""

from __future__ import annotations

from .parts import build as build_thermostat


def build(hass, name: str, options: dict):
    """The ``ThermostatModel`` for a saved ``thermostat`` part: every bound entity described, in the unit HA runs in."""
    from ...assembly import part_bindings
    from ...sources import describe_entities

    return build_thermostat(name, options, describe_entities(hass, list(part_bindings("thermostat", options).values())),
                            temperature_unit=str(hass.config.units.temperature_unit))
