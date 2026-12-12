"""The Thermostat type's model: what ``parts.build`` returns and ``types.type_for`` routes to the generic.

Pure. Every field of the old ``ExtendedAccessory`` (deleted in 0.5.0), in the same order with the same
defaults, so ``asdict`` of a thermostat (the recovery store's command binding, ``device_hap.prepare_components``) is
what it was. ``inputs``, ``humidity_kind``, ``remote_commands`` and ``speed`` are never set for a thermostat; they go
when the legacy build retires.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ...control import SWITCH_DOMAINS
from ...model import SpeedSource
from .dial import DialSpec
from .levels import LevelHandles


@dataclass(frozen=True)
class ThermostatModel:
    name: str
    kind: str
    bindings: dict
    metadata: dict
    modes: tuple[tuple[str, int], ...] = ()
    inputs: tuple[tuple[str, int], ...] = ()
    humidity_kind: int = 1
    remote_commands: tuple[tuple[int, str], ...] = ()
    temperature_unit: str = "°C"
    speed: SpeedSource | None = None
    # A Thermostat saved by the Add flow: the dial, each picked mode's target keyed by its HomeKit code
    # 1/2/3, and Auto's levels. None / {} for an entry saved before.
    dial: DialSpec | None = None
    targets: dict = field(default_factory=dict)
    levels: LevelHandles | None = None

    @property
    def entity_ids(self):
        return tuple(dict.fromkeys(self.bindings.values()))

    @property
    def reading_fallback(self):
        """The mark of a switch's power with no reading picked, so the reading is the target's own entity. A climate
        binds its mode, reading and target all to itself; the mode source's domain keeps it out."""
        temperature = self.bindings.get("temperature")
        return (str(self.bindings.get("hvac_mode") or "").split(".", 1)[0] in SWITCH_DOMAINS
                and temperature is not None and temperature == self.bindings.get("setpoint"))

    @property
    def service_count(self):
        return 1
