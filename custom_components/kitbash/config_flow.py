"""Config and options flow for Kitbash.

One entry = one HomeKit accessory. ``data`` holds the kind and the HAP port
(fixed at creation); ``options`` holds what the options flow may edit, which
reloads the entry and rebuilds the accessory.

Add opens the Add flow's page 1 at once (``engine/flow.py``'s ``AddSteps``; this
module supplies its host seams: ``_assembly_validate`` and ``_async_allocate_port``).
Configure: a ``device`` entry opens the summary page
(``KitbashOptionsFlow`` hosts the same steps on the saved device; one the pages cannot turn back keeps "delete it and
add it again"); a kitbash 0.1 entry (``fan``, ``ceiling_fan``) says delete it and add the device again
(``old_entry``). The dev kinds' steps live in ``dev_legacy/flow.py``, taken in below behind a guard: without that
directory a dev kind ends ``unknown_kind``.
"""

from __future__ import annotations

import socket
from copy import deepcopy
from typing import Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback

from .assembly import mapping_for
from .device import build_basic
from .const import (
    BASIC_KINDS, KIND_DEVICE, KIND_THERMOSTAT,
)
from .engine.flow import AddSteps

from .const import (
    CONF_AUTO_PRESET,
    CONF_DIRECTION,
    CONF_DIRECTION_REVERSED,
    CONF_KIND,
    CONF_LIGHT,
    CONF_MANUAL_PRESET,
    CONF_NAMED_SPEEDS,
    CONF_MODE,
    CONF_OMIT,
    CONF_OSCILLATE,
    CONF_PORT,
    CONF_POWER,
    CONF_SPEED,
    CONF_TEMPERATURE,
    DEFAULT_PORT_START,
    DOMAIN,
    KIND_CEILING_FAN,
    KIND_FAN,
)
from .model import (
    ModelError,
    build_assembled_fan,
    find_free_port,
)
try:
    from .dev_legacy.flow import DevConfigSteps, DevOptionsSteps
except ModuleNotFoundError as err:
    if err.name != f"{__package__}.dev_legacy":
        raise

    # Absent in a copy without ``dev_legacy/``: page 1 offers no dev start (``AddSteps``' empty ``DEV_STARTS``
    # applies) and Configure on a dev kind ends ``unknown_kind``.
    class DevConfigSteps:
        """Inert stand-in for dev_legacy.flow.DevConfigSteps: adds nothing."""

    class DevOptionsSteps:
        """Inert stand-in for dev_legacy.flow.DevOptionsSteps: no dev kind is Configured."""

        async def async_step_dev_configure(self, kind, user_input):
            return None
from .sources import (
    fan_info,
    light_info,
    mode_options,
    number_info,
    select_info,
)


def _port_is_free(port: int) -> bool:
    """Bind probe on all interfaces; runs in the executor."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as test_socket:
        test_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            test_socket.bind(("", port))
        except OSError:
            return False
    return True


async def _async_allocate_port(hass: HomeAssistant) -> int:
    """Next free port not already given to another Kitbash entry."""
    taken = {
        entry.data[CONF_PORT]
        for entry in hass.config_entries.async_entries(DOMAIN)
        if CONF_PORT in entry.data
    }
    return await hass.async_add_executor_job(
        find_free_port, DEFAULT_PORT_START, taken, _port_is_free
    )


def _validate_fan(hass: HomeAssistant, name: str | None, options: dict[str, Any]) -> str:
    """Build the model from options against live sources; return the clean name."""
    fan = build_assembled_fan(
        name,
        options.get(CONF_POWER),
        speed_entity_id=options.get(CONF_SPEED),
        direction_entity_id=options.get(CONF_DIRECTION),
        direction_reversed=bool(options.get(CONF_DIRECTION_REVERSED)),
        oscillate_entity_id=options.get(CONF_OSCILLATE),
        mode_entity_id=options.get(CONF_MODE),
        auto_option=options.get(CONF_AUTO_PRESET),
        manual_option=options.get(CONF_MANUAL_PRESET),
        light_entity_id=options.get(CONF_LIGHT),
        temperature_entity_id=options.get(CONF_TEMPERATURE),
        named_speeds=bool(options.get(CONF_NAMED_SPEEDS)),
        fan_info=fan_info(hass, options.get(CONF_POWER)),
        light_info=light_info(hass, options.get(CONF_LIGHT)),
        number_info=number_info(hass, options.get(CONF_SPEED), mapping_for(options, CONF_SPEED)),
        select_info=select_info(hass, options.get(CONF_SPEED), mapping_for(options, CONF_SPEED)),
        direction_select_info=select_info(hass, options.get(CONF_DIRECTION), mapping_for(options, CONF_DIRECTION)),
        oscillate_number_info=number_info(hass, options.get(CONF_OSCILLATE)),
        oscillate_select_info=select_info(hass, options.get(CONF_OSCILLATE)),
        mode_options=mode_options(hass, options.get(CONF_MODE)),
        omit=options.get(CONF_OMIT) or (),
    )
    return fan.name


def _validate_mappings(hass, kind, options):
    """Every stored value mapping against its entity's control (also the dev review's, ``dev_legacy``)."""
    from .assembly import clean_mappings
    from .controls import ScalarControl, validate_mapping
    from .sources import describe_entities

    for key, mapping in clean_mappings(kind, options).items():
        entity = describe_entities(hass, [mapping["entity_id"]])[0]
        try:
            validate_mapping(ScalarControl.from_attributes(entity.domain, entity.attributes), mapping)
        except (TypeError, ValueError) as err:
            raise ModelError("invalid_mapping", f"{key}: {err}") from err


def _validate_assembly(hass, kind, name, options):
    from .sources import describe_entities

    _validate_mappings(hass, kind, options)
    if kind in BASIC_KINDS:
        return build_basic(kind, name, options).name
    if kind == KIND_THERMOSTAT:
        from .assembly import part_bindings
        from .types.thermostat import parts
        return parts.build(name, options, describe_entities(hass, list(part_bindings(kind, options).values())),
                           temperature_unit=str(hass.config.units.temperature_unit)).name
    if kind in (KIND_FAN, KIND_CEILING_FAN):
        return _validate_fan(hass, name, options)
    raise KeyError(kind)


class KitbashConfigFlow(DevConfigSteps, AddSteps, ConfigFlow, domain=DOMAIN):
    """Create one accessory."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Add opens page 1 ("New device", step ``add``) at once: no menu."""
        return await self.async_step_add(user_input)

    def _assembly_validate(self, kind, name, options):
        return _validate_assembly(self.hass, kind, name, options)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> KitbashOptionsFlow:
        """Return the options flow."""
        return KitbashOptionsFlow()


class KitbashOptionsFlow(DevOptionsSteps, AddSteps, OptionsFlow):
    """Change what the accessory is built from."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure: a ``device`` entry the summary page, or ``device_no_configure`` (delete it and add it again)
        when its pages cannot turn it back; a kitbash 0.1 entry ``old_entry``; a dev kind its own steps
        (``dev_legacy``); any other kind ``unknown_kind``."""
        kind = self.config_entry.data[CONF_KIND]
        if kind == KIND_DEVICE:
            try:
                self.load_saved(self.config_entry.title, dict(self.config_entry.options))
            except ModelError:
                return self.async_abort(reason="device_no_configure")
            return await self.async_step_add_menu()
        if kind in (KIND_FAN, KIND_CEILING_FAN):
            return self.async_abort(reason="old_entry")
        if (result := await self.async_step_dev_configure(kind, user_input)) is not None:
            return result
        return self.async_abort(reason="unknown_kind")

    def _assembly_validate(self, kind, name, options):
        # An Add page's part (a kind the registry knows) is checked under its own name.
        return _validate_assembly(self.hass, kind, name, options)

    async def _device_save(self):
        """Save on a saved device: the entry's options only; no title and no port."""
        return self.async_create_entry(data=deepcopy(self._device_options))
