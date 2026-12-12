"""The Thermostat type: ``modes.py``, ``dial.py``, ``levels.py`` (its pure rules), ``parts.py`` (the model build
from saved options, the Add flow's parts and page-1 pick), ``homekit.py`` (its declaration), and the Add flow's
``pages.py``, ``options.py`` and ``pictures.py``.

Pure: nothing imported here imports Home Assistant or HAP-python. ``pages``, ``options`` and ``pictures`` are named
by module path and imported by ``engine/registry.py`` when a page needs them.
"""

from __future__ import annotations

import importlib

from ...tiles import ICON_THERMOSTAT
from ..contract import DeviceType
from .homekit import DECLARATION

TYPE = DeviceType(
    id=ICON_THERMOSTAT,
    label="Thermostat",
    icon=ICON_THERMOSTAT,
    parts=importlib.import_module(".parts", __name__),
    homekit=DECLARATION,
    pages=f"{__name__}.pages",
    options=f"{__name__}.options",
    pictures=f"{__name__}.pictures",
)
