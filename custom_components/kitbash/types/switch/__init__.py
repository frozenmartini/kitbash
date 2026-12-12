"""The Switch type: one HomeKit accessory per switch or
input_boolean, or momentary source (``const.MOMENTARY_DOMAINS``), which works as the Outlet type works. ``parts.py`` (the page-1 pick), ``homekit.py`` (its declaration),
``setup.py``, and the Add flow's ``pages.py`` (pages 2 and 3, the strip's one summary row, reopening: the Outlet's,
in the Switch's words), ``options.py`` and ``pictures.py``.

What it is published as is the device's choice (``types.published_kinds``): an ``Outlet`` (round buttons) when
the device holds two or more accessories and every one is a Switch or an Outlet, else a ``Switch``.

Pure: nothing imported here imports Home Assistant or HAP-python.
"""

from __future__ import annotations

import importlib

from ...const import KIND_SWITCH
from ...tiles import ICON_SWITCH
from ..contract import DeviceType
from .homekit import DECLARATION

TYPE = DeviceType(
    id=KIND_SWITCH,
    label="Switch",
    icon=ICON_SWITCH,
    parts=importlib.import_module(".parts", __name__),
    homekit=DECLARATION,
    pages=f"{__name__}.pages",
    options=f"{__name__}.options",
    pictures=f"{__name__}.pictures",
)
