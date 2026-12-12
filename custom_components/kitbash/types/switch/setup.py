"""The Switch type's runtime build: a saved ``switch`` part's model, ``device.build_basic``. It reads nothing from
Home Assistant. ``engine/registry.py`` finds this module by the ``TYPE.setup`` convention. A Switch the device publishes
as an Outlet is built by the Outlet's setup instead (``__init__.py`` ``_build_model``, ``types.published_kinds``)."""

from __future__ import annotations

from ...const import KIND_SWITCH
from ...device import build_basic


def build(hass, name: str, options: dict):
    """The Switch's model: a ``BasicAccessory`` of kind ``switch`` over ``options["power"]``."""
    return build_basic(KIND_SWITCH, name, options)
