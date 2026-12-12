"""The Outlet type: one HomeKit Outlet per accessory, over a switch or an
input_boolean, or a momentary source (``const.MOMENTARY_DOMAINS``), so several Outlets in one device are several accessories, beside a Thermostat, a Fan or a Light too.
``parts.py`` (the page-1 pick), ``homekit.py`` (its declaration), ``setup.py``, and the Add flow's ``pages.py`` (page 2:
a switch per outlet found and "More outlets"; page 3: a Name box per outlet; one Outlet accessory per outlet), ``options.py``
and ``pictures.py``.

Pure: nothing imported here imports Home Assistant or HAP-python.
"""

from __future__ import annotations

import importlib

from ...const import KIND_OUTLET
from ...tiles import ICON_OUTLET
from ..contract import DeviceType
from .homekit import DECLARATION

TYPE = DeviceType(
    id=KIND_OUTLET,
    label="Outlet",
    icon=ICON_OUTLET,
    parts=importlib.import_module(".parts", __name__),
    homekit=DECLARATION,
    pages=f"{__name__}.pages",
    options=f"{__name__}.options",
    pictures=f"{__name__}.pictures",
)
