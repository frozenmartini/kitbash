"""One package per type (``light``, ``fan``, ``thermostat``, ``outlet`` and ``switch``), the one dispatch rule, and the
one publish rule (``published_kinds``: a Switch published as an Outlet).

Pure: no Home Assistant or HAP-python import here, in ``types/contract.py``, or in ``types/<id>/__init__.py`` and the
modules it imports (``parts.py``, ``homekit.py``), so the tests import it. Each ``types/<id>/__init__.py`` holds one
``TYPE`` (``contract.DeviceType``); its Add-flow ``pages``, ``options`` and ``pictures`` modules are named there by
module path and imported lazily by ``engine/registry.py``, because ``pages.py`` and ``pictures.py`` import voluptuous
and Home Assistant selectors. A hook needing a Home Assistant read imports it inside the function. Import a submodule
by its dotted path only (``from .pages import x``, ``importlib.import_module(...)``), never ``from . import pages``:
that form reads the package attribute first, which a flow test can leave stale.
Production ``_make_accessory`` and the test factory both ask ``type_for``; the runtime build (``__init__.py``
``_build_model``) and the device picture (``engine/pages.py`` ``device_picture``) both ask ``published_kinds``.
"""

from __future__ import annotations

from typing import Any

from ..const import KIND_LIGHT, KIND_OUTLET, KIND_SWITCH, MOMENTARY_DOMAINS
from ..device import BasicAccessory
from ..model import AssembledFan
from .fan.homekit import DECLARATION as FAN
from .light.homekit import DECLARATION as LIGHT
from .outlet.homekit import DECLARATION as OUTLET
from .outlet.homekit import MOMENTARY as MOMENTARY_OUTLET
from .outlet.homekit import PRESET as PRESET_OUTLET
from .switch.homekit import DECLARATION as SWITCH
from .switch.homekit import MOMENTARY as MOMENTARY_SWITCH
from .switch.homekit import PRESET as PRESET_SWITCH
from .thermostat.homekit import DECLARATION as THERMOSTAT
from .thermostat.model import ThermostatModel


def type_for(model: Any):
    """The declaration ``homekit/generic.py`` publishes ``model`` with, or ``None`` for another class. A Switch or an
    Outlet over a momentary source (``MOMENTARY_DOMAINS``) has its type's ``MOMENTARY`` declaration, of the same
    ``type_id``; one carrying an ``option`` (a preset switch, Plan D) its type's ``PRESET``, chosen by the option, not
    by the domain."""
    if isinstance(model, BasicAccessory) and model.kind == KIND_LIGHT:
        return LIGHT
    momentary = isinstance(model, BasicAccessory) and model.entity_id.split(".", 1)[0] in MOMENTARY_DOMAINS
    preset = isinstance(model, BasicAccessory) and model.option is not None
    if isinstance(model, BasicAccessory) and model.kind == KIND_OUTLET:
        return PRESET_OUTLET if preset else MOMENTARY_OUTLET if momentary else OUTLET
    if isinstance(model, BasicAccessory) and model.kind == KIND_SWITCH:
        return PRESET_SWITCH if preset else MOMENTARY_SWITCH if momentary else SWITCH
    if isinstance(model, AssembledFan):
        return FAN
    if isinstance(model, ThermostatModel):
        return THERMOSTAT
    return None


def published_kinds(kinds) -> tuple:
    """Each accessory's kind as the device publishes it, given the device's stored kinds in order: a Switch is published as an Outlet (``On``, ``OutletInUse``
    true) when the device holds two or more accessories and every one is a Switch or an Outlet; otherwise every kind
    is published as stored (a lone Switch, and a Switch beside a Thermostat, a Fan or a Light, is a real Switch).
    Pure; the stored part keeps kind ``switch`` whatever it is published as."""
    kinds = tuple(kinds)
    if len(kinds) >= 2 and all(kind in (KIND_SWITCH, KIND_OUTLET) for kind in kinds):
        return tuple(KIND_OUTLET if kind == KIND_SWITCH else kind for kind in kinds)
    return kinds
