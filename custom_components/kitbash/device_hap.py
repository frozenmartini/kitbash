"""Publish device components as peer services in one standalone HAP accessory."""

from __future__ import annotations

import asyncio

from homeassistant.helpers.storage import Store
from pyhap.const import (
    CATEGORY_OUTLET,
    CATEGORY_SENSOR,
    CATEGORY_SWITCH,
)
from pyhap.util import callback as pyhap_callback

from .const import (
    CONF_CONTACT,
    CONF_POWER,
    CONF_TEMPERATURE,
    KIND_CONTACT_SENSOR,
    KIND_OUTLET,
    KIND_SWITCH,
    KIND_TEMPERATURE_SENSOR,
)
from .controls import contact_is_open
from .device import BasicAccessory, DeviceModel
from .homekit.fan_direction import FanDirectionStorage
from .hap import KitbashAccessory, _temperature_unit
from .model import ModelError, temperature_to_celsius
from .recovery import RecoveryPart, RecoverySpec
from .recovery_storage import RecoveryStorage


def validate_service_count(models) -> None:
    """Count exactly the services our constructors add, including optional peers."""
    from .types import type_for
    total = 2  # AccessoryInformation + HAPProtocolInformation
    for model in models:
        declared = type_for(model)
        if declared is not None:
            count = declared.service_count
        elif isinstance(model, BasicAccessory):
            count = 1
        elif hasattr(model, "outlet_keys"):
            count = 2 + len(model.outlet_keys) + ("label" in model.declarations) + ("thermo" in model.declarations)
        else:
            count = 1
        total += count
    if total > 100:
        raise ModelError("too_many_services", "More than HomeKit allows in one device. Remove an accessory.")


class ComponentDriver:
    """Delegate HAP transport to one driver; retain each component's own settings."""

    def __init__(self, parent, identity, options, storage):
        self.parent = parent
        self.kitbash_component_id = identity
        self.kitbash_options = options
        self.kitbash_recovery_storage = storage

    def __getattr__(self, name):
        return getattr(self.parent, name)


async def prepare_components(hass, driver, entry, model: DeviceModel):
    """Load each component's last tile values before constructing any services."""
    proxies = {}
    for part, component in model.parts:
        identity = part["id"]
        storage = RecoveryStorage(hass, f"{entry.entry_id}.{identity}")
        await storage.async_initialize({"kind": part["kind"], "options": part["options"]})
        proxies[identity] = ComponentDriver(driver, identity, part["options"], storage)
    driver.kitbash_components = proxies


class DeviceAccessory(KitbashAccessory):
    """One identity and primary service, with independently controlled peers."""

    def __init__(self, hass, driver, device: DeviceModel, entry_id, factory, labels, trace):
        from .types import type_for
        # The root has no source subscriptions; components own their controllers.
        super().__init__(hass, driver, device.name, entry_id, "Assembled device", CATEGORY_SENSOR, (), trace)
        self.components = []
        self._owners = {}
        validate_service_count([component for _, component in device.parts])
        try:
            for part, model in device.parts:
                proxy = driver.kitbash_components[part["id"]]
                component_trace = self.trace.child(f"{device.name} / {part['name']}")
                component = factory(hass, proxy, model, entry_id, labels.get(part["kind"], part["kind"]), component_trace)
                # Diagnostic writes still belong to the one HA registry device.
                self.components.append(component)
                primary = part["id"] == device.primary
                if primary:
                    self.category = component.category
                functional = [service for service in component.services
                              if service.display_name not in ("AccessoryInformation", "HAPProtocolInformation")]
                declared = type_for(model)
                expected = declared.service_count if declared is not None else 1
                if part.get("single_service") and len(functional) != expected:
                    raise ModelError("unsupported_accessory", "Add each peer as a separate accessory")
                chosen = next((service for service in functional if service.is_primary_service), functional[0])
                for service in functional:
                    service.is_primary_service = primary and service is chosen
                    self.add_service(service)
                    for char in service.characteristics:
                        self._owners[self.iid_manager.get_iid(char)] = component
            if len(self.services) > 100:
                raise ModelError("too_many_services", "More than HomeKit allows in one device. Remove an accessory.")
        except Exception:
            # Constructors seed controllers. Cancel any startup work on failure.
            for component in self.components:
                hass.async_create_task(component.stop(), eager_start=False)
            raise

    @property
    def available(self):
        return any(component.available for component in self.components)

    def characteristic_fault(self, iid):
        owner = self._owners.get(iid)
        return owner.characteristic_fault(iid) if owner else False

    @pyhap_callback
    def run(self):
        for component in self.components:
            component.run()

    async def stop(self):
        await asyncio.gather(*(component.stop() for component in self.components))
        await super().stop()


class BasicAccessoryHAP(KitbashAccessory):
    """Individual switch/outlet/read-only sensor for use as a device component."""

    def __init__(self, hass, driver, model: BasicAccessory, entry_id, trace=None):
        category = {KIND_SWITCH: CATEGORY_SWITCH, KIND_OUTLET: CATEGORY_OUTLET}.get(model.kind, CATEGORY_SENSOR)
        super().__init__(hass, driver, model.name, entry_id, model.kind, category, model.entity_ids, trace)
        self.basic = model
        name, char, self.role = {
            KIND_SWITCH: ("Switch", "On", CONF_POWER),
            KIND_OUTLET: ("Outlet", "On", CONF_POWER),
            KIND_TEMPERATURE_SENSOR: ("TemperatureSensor", "CurrentTemperature", CONF_TEMPERATURE),
            KIND_CONTACT_SENSOR: ("ContactSensor", "ContactSensorState", CONF_CONTACT),
        }[model.kind]
        self.service = self.add_preload_service(name, ["Name", "ConfiguredName"], unique_id=model.entity_id)
        self.service.is_primary_service = True
        for label in ("Name", "ConfiguredName"):
            self.service.configure_char(label, value=model.name)
        self.char_control = self.service.configure_char(char, value=0,
            **({"properties": {"minValue": -273, "maxValue": 999}} if model.kind == KIND_TEMPERATURE_SENSOR else {}))
        self.char_in_use = (self.service.configure_char("OutletInUse", value=True)
                           if model.kind == KIND_OUTLET else None)
        if model.kind in (KIND_SWITCH, KIND_OUTLET):
            self.service.setter_callback = self._set_chars
        self._seed()

    def recovery_spec(self) -> RecoverySpec:
        basic = self.basic
        return RecoverySpec((
            RecoveryPart(basic.entity_id, self.role, (self.char_control, getattr(self, "char_in_use", None)),
                         numeric=basic.kind == "temperature_sensor",
                         validator=self._recovery_contact_valid(basic.entity_id)
                         if basic.kind == "contact_sensor" and basic.entity_id.startswith("sensor.") else None),
        ))

    def _update_from_state(self, entity_id, state):
        kind = self.basic.kind
        if kind == KIND_TEMPERATURE_SENSOR:
            value = temperature_to_celsius(self._scalar(state, self.role), _temperature_unit(state))
        elif kind == KIND_CONTACT_SENSOR:
            if entity_id.startswith("sensor."):
                opened = contact_is_open(state.state, self._mapping(entity_id, self.role))
            else:
                opened = self._state_on(state, self.role)
            value = int(opened != self.basic.inverted) if opened is not None else None
        else:
            value = self._state_on(state, self.role)
        if value is not None:
            self._push(self.char_control, value, entity_id)

    def _set_chars(self, values):
        self._record_write(self.service, values)
        entity_id = self.basic.entity_id
        domain = entity_id.split(".", 1)[0]
        if "On" in values and not values["On"]:
            self._call(domain, "turn_off", {"entity_id": entity_id}, role=self.role)
        elif "On" in values:
            self._call(domain, "turn_on", {"entity_id": entity_id}, role=self.role)


async def cleanup_components(hass, entry_id, active_ids=()):
    """Retire removed component stores only after the replacement is serving."""
    store = Store(hass, 1, f"kitbash.components.{entry_id}")
    previous = await store.async_load() or []
    if not isinstance(previous, list):
        previous = []
    for identity in previous:
        # Only our own validated identities may become storage keys.
        if isinstance(identity, str) and len(identity) == 32 and all(c in "0123456789abcdef" for c in identity) and identity not in active_ids:
            await FanDirectionStorage(hass, f"{entry_id}.{identity}").async_remove()
            await RecoveryStorage(hass, f"{entry_id}.{identity}").async_remove()
    if active_ids:
        await store.async_save(list(active_ids))
    else:
        await store.async_remove()
