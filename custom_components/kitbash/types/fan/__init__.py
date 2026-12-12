"""The Fan type: ``parts.py`` (roles, source domains, the model build, the Add flow's parts and picks),
``homekit.py`` (its declaration), and the Add flow's ``pages.py``, ``options.py`` and ``pictures.py``.

Pure: nothing imported here imports Home Assistant or HAP-python. ``pages``, ``options`` and ``pictures`` are named
by module path and imported by ``engine/registry.py`` when a page needs them.
"""

from __future__ import annotations

import importlib

from ...tiles import ICON_FAN
from ..contract import DeviceType
from .homekit import DECLARATION

TYPE = DeviceType(
    id=ICON_FAN,
    label="Fan",
    icon=ICON_FAN,
    parts=importlib.import_module(".parts", __name__),
    homekit=DECLARATION,
    pages=f"{__name__}.pages",
    options=f"{__name__}.options",
    pictures=f"{__name__}.pictures",
)
