"""Associate controls and derived readings with their underlying HA sources."""

from __future__ import annotations

from typing import Any

from .model import speed_to_homekit
from .recovery import RecoverySpec, finite

_SPEC_PROVIDERS: dict[str, Any] = {}


def register_spec_provider(class_name: str, provider: Any) -> None:
    """Let a module outside the root say what a class's recovery binds, by class name."""
    _SPEC_PROVIDERS[class_name] = provider


def spec_for(accessory: Any) -> RecoverySpec | None:
    """The accessory's spec: a registered provider for a class in its MRO, else its own method, else None."""
    for cls in type(accessory).__mro__:
        provider = _SPEC_PROVIDERS.get(cls.__name__)
        if provider is not None:
            return provider(accessory)
    method = getattr(accessory, "recovery_spec", None)
    return method() if method is not None else None


def speed_valid(source: Any) -> Any:
    """The validator for a speed part: the percentage or the select/number state maps to a HomeKit speed."""
    return lambda state: (
        (source.domain != "fan" or finite(state.attributes.get("percentage")))
        and speed_to_homekit(source, state.attributes.get("percentage")
            if source.domain == "fan" else state.state) is not None)


def mode_preset_valid(state: Any) -> bool:
    """The validator for a fan-domain mode part: a preset is known, or the fan is simply on."""
    return (state.attributes.get("preset_mode") not in ("unknown", "unavailable")
            and (state.attributes.get("preset_mode") is not None or state.state == "on"))


def configure_recovery(accessory: Any) -> None:
    """Bind the accessory's sources as its spec says; an accessory with no spec binds nothing."""
    spec = spec_for(accessory)
    if spec is not None:
        accessory._recovery.apply(spec)
