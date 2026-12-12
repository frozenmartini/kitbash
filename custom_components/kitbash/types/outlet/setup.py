"""The Outlet type's runtime build: a saved ``outlet`` part's model, ``device.build_basic``. It reads
nothing from Home Assistant. ``engine/registry.py`` finds this module by the ``TYPE.setup`` convention."""

from __future__ import annotations

from ...const import KIND_OUTLET
from ...device import build_basic


def build(hass, name: str, options: dict):
    """The Outlet's model: a ``BasicAccessory`` of kind ``outlet`` over ``options["power"]``."""
    return build_basic(KIND_OUTLET, name, options)
