"""The HomeKit side: one standalone accessory per config entry, on Kitbash's own
HAP-python driver.

Why not Home Assistant's HomeKit bridge: its ``get_accessory`` maps exactly one
entity to one accessory, with no way to put several entities' services into one.
Running our own ``AccessoryDriver`` gives full control of the accessory shape.
Each entry is published as a *standalone* accessory (AID 1), not bridged, so it
pairs on its own and Home shows it as one device.

Threading follows Home Assistant's own HomeKit integration: the driver runs on
``hass.loop``; ``run``/``stop`` and the driver's pair/unpair hooks are marked as
HAP-python callbacks so they execute in the loop instead of an executor thread;
characteristic and service setters are invoked by HAP-python in the loop.
"""

from __future__ import annotations

import asyncio
import io
import logging
import secrets
from typing import Any
from uuid import UUID

from pyhap.accessory import Accessory
from pyhap.accessory_driver import AccessoryDriver
from pyhap.characteristic import Characteristic
from pyhap.service import Service
from pyhap.const import (
    HAP_PERMISSION_NOTIFY,
    HAP_REPR_ACCS,
    HAP_REPR_CHARS,
    HAP_REPR_IID,
    HAP_REPR_STATUS,
    HAP_REPR_VALUE,
    HAP_SERVER_STATUS,
    STANDALONE_AID,
)
from pyhap.util import callback as pyhap_callback
import pyqrcode

from aiohttp import web

from homeassistant.components import persistent_notification
from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import (
    CALLBACK_TYPE,
    Event,
    EventStateChangedData,
    HomeAssistant,
    State,
    callback,
)
from homeassistant.exceptions import Unauthorized
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    DATA_PAIRING_QR,
    DOMAIN,
    MANUFACTURER,
    PAIRING_QR_URL,
    SIGNAL_WRITE,
    VERSION,
)
from .iids import KitbashIIDManager
from .controls import SCALAR_DOMAINS, ScalarControl, contact_is_open
from .assembly import mapping_for
from .recovery import RecoverySpec, SourceRecovery, readable
from .recovery_bindings import configure_recovery
from .const import (
    CONF_VALUE_MAPPINGS, CONF_OSCILLATE,
    CONF_LIGHT,
    CONF_TEMPERATURE, CONF_THERMOSTAT,
)
from .trace import Tracer
from .model import (
    NUMBER_DOMAINS,
    SELECT_DOMAIN,
    OscillateSource,
    oscillate_chosen,
    oscillate_from_homekit,
    oscillate_to_homekit,
)

_LOGGER = logging.getLogger(__name__)

# Home Assistant fan/light vocabulary (kept local: no import of those platforms).
FAN_DOMAIN = "fan"
ATTR_OSCILLATING = "oscillating"
ATTR_BRIGHTNESS = "brightness"
ATTR_UNIT_OF_MEASUREMENT = "unit_of_measurement"
# works_with_alexa leaves the unit off when Alexa reports a bare "Degrees" and
# puts the scale here instead; without this a Fahrenheit reading would be taken
# for Celsius. Same class of bug as the shower setpoint (2026-09-14).
ATTR_REPORTED_UNIT = "reported_unit"
SERVICE_OSCILLATE = "oscillate"
# water_heater and climate share these: both publish current_temperature /
# temperature as state attributes (checked against Home Assistant's own const.py
# for each domain, 2026-09-14).
ATTR_TEMPERATURE = "temperature"
ATTR_CURRENT_TEMPERATURE = "current_temperature"

NOTIFICATION_ID = f"{DOMAIN}_pairing_{{entry_id}}"


@callback
def _temperature_unit(state: State) -> str | None:
    """The scale a temperature entity reports in, or None if it says nothing."""
    return state.attributes.get(ATTR_UNIT_OF_MEASUREMENT) or state.attributes.get(
        ATTR_REPORTED_UNIT
    )


# --- Pairing notification ---------------------------------------------------------
@callback
def async_show_setup_message(
    hass: HomeAssistant, entry_id: str, name: str, pincode: bytes, uri: str
) -> None:
    """Tell the user how to pair: a QR code, or the pin by hand.

    The QR is drawn the way Home Assistant's bridge draws its own: an SVG held
    in memory and served by ``KitbashPairingQRView`` behind a fresh secret, as
    notification markdown cannot carry a login. The URI's setup id is made anew
    at each Core start, so the picture is only good until the next one.
    """
    pin = pincode.decode()
    buffer = io.BytesIO()
    pyqrcode.create(uri).svg(buffer, scale=5, module_color="#000", background="#FFF")
    secret = secrets.token_hex(32)
    hass.data.setdefault(DOMAIN, {}).setdefault(DATA_PAIRING_QR, {})[entry_id] = (
        secret,
        buffer.getvalue(),
    )
    message = (
        f"**{name}** is ready to pair. Scan the QR code with the Home app "
        "(Add Accessory), or choose *More options…*, select it from the list "
        "and enter this code:\n"
        f"### {pin}\n"
        f"![QR code]({PAIRING_QR_URL}?{entry_id}-{secret})"
    )
    persistent_notification.async_create(
        hass, message, "Kitbash HomeKit pairing", NOTIFICATION_ID.format(entry_id=entry_id)
    )


@callback
def async_dismiss_setup_message(hass: HomeAssistant, entry_id: str) -> None:
    """Remove the pairing notification and stop serving its QR code."""
    hass.data.get(DOMAIN, {}).get(DATA_PAIRING_QR, {}).pop(entry_id, None)
    persistent_notification.async_dismiss(
        hass, NOTIFICATION_ID.format(entry_id=entry_id)
    )


class KitbashPairingQRView(HomeAssistantView):
    """Serve an unpaired entry's QR code to the pairing notification.

    No login, as the notification's image cannot send one (Home Assistant's
    bridge does the same): the query is ``<entry_id>-<secret>``, and only the
    secret of the notification now shown, for an entry still unpaired, works.
    """

    url = PAIRING_QR_URL
    name = "api:kitbash:pairingqr"
    requires_auth = False

    async def get(self, request: web.Request) -> web.Response:
        """Return the QR SVG, or refuse."""
        entry_id, _, secret = request.query_string.partition("-")
        hass = request.app[KEY_HASS]
        held = hass.data.get(DOMAIN, {}).get(DATA_PAIRING_QR, {}).get(entry_id)
        if not secret or held is None or not secrets.compare_digest(secret, held[0]):
            raise Unauthorized
        return web.Response(body=held[1], content_type="image/svg+xml")


# --- Driver ----------------------------------------------------------------------
class KitbashDriver(AccessoryDriver):
    """AccessoryDriver that shows/dismisses the pairing notification."""

    def __init__(
        self, hass: HomeAssistant, entry_id: str, title: str, **kwargs: Any
    ) -> None:
        super().__init__(**kwargs)
        self.hass = hass
        self.entry_id = entry_id
        self.title = title

    @pyhap_callback
    def pair(
        self, client_username_bytes: bytes, client_public: str, client_permissions: int
    ) -> bool:
        """Dismiss the setup message once a controller pairs."""
        success = super().pair(client_username_bytes, client_public, client_permissions)
        if success:
            async_dismiss_setup_message(self.hass, self.entry_id)
        return bool(success)

    @pyhap_callback
    def unpair(self, client_uuid: UUID) -> None:
        """Show the setup message again once the last controller unpairs."""
        super().unpair(client_uuid)
        if self.state.paired:
            return
        # Removed from the Home app: a re-add starts from the HA names.
        if (name_storage := getattr(self, "name_storage", None)) is not None:
            name_storage.async_clear()
        async_show_setup_message(
            self.hass,
            self.entry_id,
            self.title,
            self.state.pincode,
            self.accessory.xhm_uri(),
        )

    # -- the wire as a whole --
    # Each accessory traces its own writes and pushes. These three see what the
    # controller itself does -- fetch the database, read, subscribe, write --
    # which is the only way to tell "not published" from "not drawn", and the
    # reason the dummy shower can answer questions the real one cannot.
    @property
    def _trace(self) -> Tracer | None:
        trace = getattr(self.accessory, "trace", None)
        return trace if trace is not None and trace.enabled else None

    def _name_of(self, iid: Any) -> str:
        """``Valve.Active`` for an instance id, so the trace reads without a lookup."""
        obj = self.accessory.iid_manager.get_obj(iid) if self.accessory else None
        if isinstance(obj, Characteristic):
            service = getattr(obj.service, "display_name", None)
            return f"{service}.{obj.display_name}" if service else obj.display_name
        return getattr(obj, "display_name", None) or f"iid {iid}"

    def get_accessories(self, include_value: bool = True) -> dict[str, Any]:
        """GET /accessories: the controller (re)fetching the whole database.

        Called from two places in HAP-python and only one of them is a
        controller. ``async_start`` calls it with ``include_value=False`` to
        hash the database and decide whether to bump the config number; the
        HTTP handler calls it with the default. Tracing both put eleven
        "HK fetched" lines in the log at every publish that no phone had asked
        for (measured 2026-09-14), which is the same trap as reading a
        subscription as a read. Only the real fetch is traced.
        """
        response = super().get_accessories(include_value)
        if include_value and (trace := self._trace) is not None:
            services = sum(
                len(acc.get("services", ())) for acc in response.get(HAP_REPR_ACCS, ())
            )
            trace.event("hk_fetch", services=services)
        return response

    def get_characteristics(self, char_ids: list[str]) -> dict[str, Any]:
        """GET /characteristics: what the controller asked for and what it got."""
        response = super().get_characteristics(char_ids)
        # HAP-python (5.1+) answers No Response for every characteristic when `available` is False, that is when
        # every source is unavailable. Short of that, report a part's failure on its own characteristic.
        for rep in response.get(HAP_REPR_CHARS, ()):
            if self.accessory.characteristic_fault(rep.get(HAP_REPR_IID)):
                rep.pop(HAP_REPR_VALUE, None)
                rep[HAP_REPR_STATUS] = HAP_SERVER_STATUS.SERVICE_COMMUNICATION_FAILURE
        if (trace := self._trace) is not None:
            chars = []
            for rep in response.get(HAP_REPR_CHARS, ()):
                name = self._name_of(rep.get(HAP_REPR_IID))
                if HAP_REPR_VALUE in rep:
                    chars.append({"char": name, "value": rep[HAP_REPR_VALUE]})
                else:
                    chars.append({"char": name, "status": rep.get(HAP_REPR_STATUS)})
            trace.event("hk_read", chars=chars)
        return response

    def set_characteristics(self, chars_query: dict[str, Any], client_addr: Any) -> Any:
        """PUT /characteristics: writes and event subscriptions, exactly as sent."""
        if (trace := self._trace) is not None:
            chars = []
            for query in chars_query.get(HAP_REPR_CHARS, ()):
                char = {"char": self._name_of(query.get(HAP_REPR_IID))}
                if HAP_REPR_VALUE in query:
                    char["value"] = query[HAP_REPR_VALUE]
                if HAP_PERMISSION_NOTIFY in query:
                    char["events"] = bool(query[HAP_PERMISSION_NOTIFY])
                chars.append(char)
            # The address tells a phone from a home hub, which is the only way
            # to know whether two identical writes a second apart were one
            # finger or two devices (2026-09-14: two Faucet.Active=1, unknown).
            who = client_addr[0] if isinstance(client_addr, tuple) and client_addr else "?"
            trace.event("hk_put", **{"from": who, "chars": chars})
        # Every write goes to HAP-python, a control showing "No Response" included: kitbash refuses nothing, and HA
        # itself skips an action on an unavailable entity.
        return super().set_characteristics(chars_query, client_addr)


# --- Accessory base ------------------------------------------------------------------
class KitbashAccessory(Accessory):
    """A standalone accessory fed by one or more Home Assistant entities.

    Subclasses add their services in ``__init__``, then call ``_seed()``; they
    implement ``_update_from_state`` (HA -> HomeKit) and use ``_call`` for
    HomeKit -> HA writes.
    """

    def __init__(
        self,
        hass: HomeAssistant,
        driver: KitbashDriver,
        name: str,
        entry_id: str,
        model: str,
        category: int,
        entity_ids: tuple[str, ...],
        trace: Tracer | None = None,
    ) -> None:
        # Instance ids come from the entry's own store when there is one, so
        # they survive a change of shape -- see iids.py. The driver carries it
        # rather than every subclass taking another argument.
        storage = getattr(driver, "iid_storage", None)
        super().__init__(
            driver,
            name,
            aid=STANDALONE_AID,
            iid_manager=KitbashIIDManager(storage) if storage is not None else None,
        )
        self.trace = trace or Tracer(name, None)
        self.hass = hass
        self._options = getattr(driver, "kitbash_options", {})
        self.category = category
        self.set_info_service(
            manufacturer=MANUFACTURER,
            model=model,
            serial_number=entry_id,
            firmware_revision=VERSION,
        )
        self.entry_id = entry_id
        self._entity_ids = entity_ids
        self._reachable: set[str] = set()
        self._unsub: CALLBACK_TYPE | None = None
        self._last_states: dict[str, State] = {}
        # Every state applied, unreadable ones included: a change releases the hold on that entity's controls.
        self._seen: dict[str, tuple | None] = {}
        self._recovery = SourceRecovery(self, getattr(driver, "kitbash_recovery_storage", None))
        self._recovery_initialized = False

    def add_service(self, *services: Service) -> None:
        """Namespace component services before their persistent IIDs are assigned."""
        identity = getattr(self.driver, "kitbash_component_id", None)
        if identity:
            for service in services:
                service.unique_id = f"{identity}:{service.unique_id or ''}"
        super().add_service(*services)

    @callback
    def _record_write(self, service: Service, raw: dict[str, Any]) -> None:
        """Publish one HomeKit write to the diagnostic sensor.

        ``raw`` is exactly what the controller sent (HAP-python hands the
        service setter the request values); ``stored`` is what HAP-python kept
        after snapping to minStep and clamping, i.e. the characteristic's value.
        """
        stored = {
            char.display_name: char.value
            for char in service.characteristics
            if char.display_name in raw
        }
        _LOGGER.debug("%s: HomeKit wrote %s -> stored %s", self.display_name, raw, stored)
        self.trace.event("hk_write", service=service.display_name, raw=raw, stored=stored)
        async_dispatcher_send(
            self.hass,
            SIGNAL_WRITE.format(entry_id=self.entry_id),
            {
                "service": service.display_name,
                "raw": dict(raw),
                "stored": stored,
                "received_at": dt_util.utcnow().isoformat(),
                **({"accessory": self.display_name, "component_id": self.driver.kitbash_component_id}
                   if getattr(self.driver, "kitbash_component_id", None) else {}),
            },
        )

    def recovery_spec(self) -> RecoverySpec | None:
        """What this accessory's source recovery binds; the root keeps none."""
        return None

    def _recovery_contact_valid(self, entity_id: str) -> Any:
        """The validator for a contact sensor read from a `sensor.` entity: its state maps to open or closed."""
        return lambda state: contact_is_open(state.state, self._mapping(entity_id, "contact")) is not None

    def _seed(self) -> None:
        """Load current HA state so the first GET after start is right."""
        if hasattr(self, "_recovery") and not self._recovery_initialized:
            configure_recovery(self)
            self._recovery.restore()
            self._recovery_initialized = True
        for entity_id in self._entity_ids:
            self._apply_state(entity_id, self.hass.states.get(entity_id))

    # -- lifecycle (called by the driver) --
    @pyhap_callback
    @callback
    def run(self) -> None:
        """Driver started: subscribe to the source entities."""
        self._seed()
        self._unsub = async_track_state_change_event(
            self.hass, list(self._entity_ids), self._async_state_changed
        )

    async def stop(self) -> None:
        """Driver stopping: drop the subscription."""
        if self._unsub:
            self._unsub()
            self._unsub = None
        await self._recovery.stop()

    def setup_message(self) -> None:
        """Silence HAP-python's stdout QR code; the notification covers it."""

    @property
    def available(self) -> bool:
        """The accessory answers while any of its sources has a state other than ``unavailable``."""
        return bool(self._reachable)

    def characteristic_fault(self, iid: int | None) -> bool:
        """Whether a specific characteristic answers "No Response": an entity behind it is unavailable or missing."""
        return self._recovery.fault(self.iid_manager.get_obj(iid))

    def _source_state(self, entity_id: str) -> State | None:
        """Cached states feed derived displays; write readiness uses live state."""
        state = self.hass.states.get(entity_id)
        if readable(state):
            return state
        return self._last_states.get(entity_id)

    # -- HA -> HomeKit --
    @callback
    def _async_state_changed(self, event: Event[EventStateChangedData]) -> None:
        entity_id = event.data["entity_id"]
        new_state = event.data["new_state"]
        if self.trace.enabled:
            self._trace_entity_change(entity_id, event.data["old_state"], new_state)
        self._apply_state(entity_id, new_state)

    def _trace_entity_change(
        self, entity_id: str, old: State | None, new: State | None
    ) -> None:
        """Record what changed on a source entity, or that nothing did. Called only while tracing."""
        if new is None:
            self.trace.event("entity", entity=entity_id, change="removed",
                             old=old.state if old else None, new=None)
            return
        if old is None:
            self.trace.event("entity", entity=entity_id, change="appeared",
                             old=None, new=new.state, attrs=dict(new.attributes))
            return
        changed_attrs = {
            key: [old.attributes.get(key), new.attributes.get(key)]
            for key in set(old.attributes) | set(new.attributes)
            if old.attributes.get(key) != new.attributes.get(key)
        }
        if old.state == new.state and not changed_attrs:
            self.trace.event("entity", entity=entity_id, change="unchanged", old=old.state, new=new.state)
            return
        self.trace.event("entity", entity=entity_id, change="changed",
                         old=old.state, new=new.state, attrs=changed_attrs)

    @callback
    def _push(self, char: Characteristic | None, value: Any, source: str) -> None:
        """Push a value into a characteristic, tracing old -> new.

        ``None`` is accepted and does nothing: which services an accessory
        publishes depends on its options, so a caller that has a value to
        publish should not also have to know whether there is anywhere to put it.

        Named ``Service.Characteristic``: a valve system has an ``Active`` on
        the Faucet and one per Valve, and a trace that says only "Active"
        cannot be read at all (2026-09-14).
        """
        if char is None:
            return
        recovery = getattr(self, "_recovery", None)
        if recovery is not None and not recovery.accepts_push(char, source):
            return
        old = char.value
        char.set_value(value)
        if recovery is not None:
            recovery.remember(char)
        if self.trace.enabled:  # the hot path: off, no name and no fields are built
            service = getattr(char.service, "display_name", None)
            name = f"{service}.{char.display_name}" if service else char.display_name
            self.trace.event("push", char=name, old=old, new=char.value, source=source, unchanged=char.value == old)

    @callback
    def _apply_state(self, entity_id: str, state: State | None) -> None:
        """One entity's state: a change from the last one seen releases the hold on its controls (any change,
        ``unavailable`` and back included); a state other than ``unavailable`` keeps the accessory reachable; an
        unreadable one (``unknown``, out of range) pushes nothing, so the last value stays."""
        recovery = getattr(self, "_recovery", None)
        seen = None if state is None else (state.state, state.attributes)
        seen_states = self.__dict__.setdefault("_seen", {})
        if recovery is not None and (entity_id not in seen_states or seen_states[entity_id] != seen):
            recovery.release(entity_id)
        seen_states[entity_id] = seen
        if state is None or state.state == STATE_UNAVAILABLE:
            self._reachable.discard(entity_id)
        else:
            self._reachable.add(entity_id)
        if not readable(state) or recovery is not None and not recovery.live_available(entity_id):
            if recovery is not None:
                recovery.sync()
            return
        if recovery is not None:
            self._last_states[entity_id] = state
        try:
            self._update_from_state(entity_id, self._part_state(entity_id, state))
        except (TypeError, ValueError, OverflowError) as err:
            _LOGGER.warning("%s: invalid source reading from %s: %s", self.display_name, entity_id, err)
        if recovery is not None:
            recovery.sync()

    @callback
    def _update_from_state(self, entity_id: str, state: State) -> None:
        """Push a live HA state into the characteristics. Subclasses implement."""
        raise NotImplementedError

    # -- HomeKit -> HA --
    def _mapping(self, entity_id: str, role: str | None = None) -> dict:
        options = getattr(self, "_options", {})
        if role is not None:
            mapping = mapping_for(options, role)
            return mapping if mapping.get("entity_id") == entity_id else {}
        matches = [value for key in (options.get(CONF_VALUE_MAPPINGS) or {})
                   if (value := mapping_for(options, key)).get("entity_id") == entity_id]
        return matches[0] if len(matches) == 1 else {}

    def _control(self, state: State, role: str | None = None) -> ScalarControl:
        control = ScalarControl.from_attributes(state.entity_id.split(".", 1)[0], state.attributes)
        return control.with_mapping(self._mapping(state.entity_id, role))

    def _state_on(self, state: State, role: str | None = None) -> bool:
        if state.entity_id.split(".", 1)[0] in SCALAR_DOMAINS:
            try:
                return self._control(state, role).is_on(state.state) is True
            except ValueError:
                return False
        return state.state == STATE_ON

    def _scalar(self, state: State, role: str | None = None) -> Any:
        if state.entity_id.startswith("select."):
            return self._control(state, role).scalar(state.state)
        return state.state

    def _part_state(self, entity_id: str, state: State) -> State:
        """Supply attributes native entities normally carry for scalar parts."""
        domain = entity_id.split(".", 1)[0]
        if domain not in SCALAR_DOMAINS:
            return state
        attrs = dict(state.attributes)
        brightness = self._control(state, CONF_LIGHT).percentage(state.state)
        if brightness is not None:
            attrs.setdefault(ATTR_BRIGHTNESS, round(brightness * 255 / 100))
        scalar = self._control(state, CONF_THERMOSTAT).scalar(state.state)
        attrs.setdefault(ATTR_CURRENT_TEMPERATURE, scalar)
        attrs.setdefault(ATTR_TEMPERATURE, scalar)
        for role in (CONF_TEMPERATURE, "reading"):
            mapping = self._mapping(entity_id, role)
            if mapping.get("unit"):
                attrs[ATTR_UNIT_OF_MEASUREMENT] = mapping["unit"]
        return State(entity_id, state.state, attrs)

    def _swing_value(self, state: State, source: OscillateSource, raw: Any, role: str) -> int | None:
        """SwingMode from a source; a chosen Off/On pair reads exactly, any other value is left alone."""
        mapping = self._mapping(state.entity_id, role)
        if source.domain in SCALAR_DOMAINS and "off" in mapping and "on" in mapping:
            return oscillate_chosen(source.domain, mapping["off"], mapping["on"], raw)
        if "off" in mapping and "on" in mapping:  # a toggle or a fan's own, its Off and On as "off"/"on"
            plain = oscillate_to_homekit(source, raw)
            return None if plain is None else oscillate_chosen(source.domain, mapping["off"], mapping["on"], ("off", "on")[plain])
        if mapping:
            return int(self._state_on(state, role))
        return oscillate_to_homekit(source, raw)

    @callback
    def _write_oscillate(self, source: OscillateSource, value: int) -> None:
        role = CONF_OSCILLATE
        mapping = self._mapping(source.entity_id, role)
        if source.domain not in SCALAR_DOMAINS and "off" in mapping and "on" in mapping:
            # A toggle or a fan's own with its Off and On chosen ("off"/"on", maybe swapped).
            value = int(mapping["on" if value == 1 else "off"] == "on")
        elif mapping:
            self._call(source.domain, SERVICE_OSCILLATE,
                       {ATTR_ENTITY_ID: source.entity_id, ATTR_OSCILLATING: value == 1}, role=role)
            return
        target = oscillate_from_homekit(source, value)
        if source.domain == FAN_DOMAIN:
            service, payload = SERVICE_OSCILLATE, {ATTR_OSCILLATING: target}
        elif source.domain in NUMBER_DOMAINS:
            service, payload = "set_value", {"value": target}
        elif source.domain == SELECT_DOMAIN:
            service, payload = "select_option", {"option": target}
        else:
            service, payload = SERVICE_TURN_ON if target else SERVICE_TURN_OFF, {}
        self._call(source.domain, service, {ATTR_ENTITY_ID: source.entity_id, **payload}, role=role)

    @callback
    def _call(self, domain: str, service: str, data: dict[str, Any], *, role: str | None = None
              ) -> asyncio.Task[bool] | bool:
        """Run a service call from a HomeKit write (HAP-python calls us in the loop), at once: nothing is staged or
        refused, an unavailable source included (HA skips it). Returns the task running it; ``False`` when
        nothing is sent (stopped, or a scalar source with no state or a value its control refuses, which resyncs the
        source). An in-order sender awaits the task and stops on ``False``; every other caller ignores the result."""
        entity_id = data.get(ATTR_ENTITY_ID)
        recovery = getattr(self, "_recovery", None)
        if recovery is not None and recovery.stopped:
            return False
        source_domain = entity_id.split(".", 1)[0] if isinstance(entity_id, str) else domain
        if source_domain in SCALAR_DOMAINS:
            state = self.hass.states.get(entity_id)
            try:
                if state is None:
                    raise ValueError("The source entity is unavailable")
                service, data = self._control(state, role).service(service, data)
            except (TypeError, ValueError) as err:
                _LOGGER.error("%s: cannot write %s: %s", self.display_name, entity_id, err)
                # Nothing was sent: the tile shows the entity's state at once, a hold on it included.
                if recovery is not None:
                    recovery.release(entity_id)
                self._apply_state(entity_id, state)
                return False
            domain = source_domain
        _LOGGER.debug("%s: HomeKit -> %s.%s %s", self.display_name, domain, service, data)
        self.trace.event("call", domain=domain, service=service, data=data)
        return self.hass.async_create_task(
            self._async_call(domain, service, data), eager_start=True
        )

    async def _async_call(self, domain: str, service: str, data: dict[str, Any]) -> bool:
        try:
            await self.hass.services.async_call(domain, service, data, blocking=True)
            self.trace.event("call_done", domain=domain, service=service)
            if (recovery := getattr(self, "_recovery", None)) is not None:
                recovery.sync()
            return True
        except Exception as err:  # noqa: BLE001 - surface any failure, then resync
            _LOGGER.exception("%s: %s.%s %s failed", self.display_name, domain, service, data)
            self.trace.event("call_failed", domain=domain, service=service, error=str(err))
            entity_id = data.get(ATTR_ENTITY_ID)
            if isinstance(entity_id, str):
                # The entity's controls show its current state at once, with no fault.
                if (recovery := getattr(self, "_recovery", None)) is not None:
                    recovery.release(entity_id)
                self._apply_state(entity_id, self.hass.states.get(entity_id))
            return False
