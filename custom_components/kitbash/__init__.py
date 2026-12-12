"""The Kitbash integration.

Each config entry is one HomeKit accessory published on Kitbash's own HAP-python
driver (see ``hap.py``). There are no Home Assistant entities yet: the product is
the accessory in the Home app, built from raw entities that already exist.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from types import SimpleNamespace
import importlib
import logging
import os
import socket

from homeassistant.components import network, zeroconf
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
import voluptuous as vol
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr, instance_id
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import STORAGE_DIR

from .const import (
    CONF_DEV_MODE,
    CONF_OUTPUT,
    DATA_DEV_MODE,
    CONF_KIND,
    CONF_PORT,
    DATA_REPORT,
    DOMAIN,
    MANUFACTURER,
    OUTPUT_HOMEKIT,
    PERSIST_FILE_TEMPLATE,
    VERSION,
)
try:
    from .barebones import BarebonesError
except ModuleNotFoundError as err:
    if err.name != f"{__name__}.barebones":
        raise

    class BarebonesError(Exception):
        """Absent in a copy without the barebones modules; nothing raises it."""
from .device import DeviceModel, component_options, validate_device
from .device_hap import DeviceAccessory, prepare_components, cleanup_components
from .const import KIND_CEILING_FAN, KIND_DEVICE, KIND_FAN
try:
    from .dev_legacy import recovery as _dev_legacy_recovery  # noqa: F401  (registers the shower's spec)
except ModuleNotFoundError as err:
    if err.name != f"{__name__}.dev_legacy":
        raise
try:
    from .dev_legacy import wiring as _dev_legacy
except ModuleNotFoundError as err:
    if err.name != f"{__name__}.dev_legacy":
        raise
    _dev_legacy = None
_LEGACY_KINDS = _dev_legacy.KINDS if _dev_legacy else ()
from .iids import KitbashIIDStorage
from .names import KitbashNameStorage, renamed_options, service_key
from .homekit.fan_direction import FanDirectionStorage
from .homekit.generic import GenericAccessory
from .recovery_storage import RecoveryStorage
from .hap import (
    KitbashAccessory,
    KitbashDriver,
    KitbashPairingQRView,
    async_dismiss_setup_message,
    async_show_setup_message,
)
from .model import ModelError
# The reads the types' setup modules make inside ``build``: imported here, in Home Assistant's import executor, so a
# part's first build imports nothing on the event loop.
from .sources import describe_entities, fan_info, light_info, mode_options, number_info, select_info  # noqa: F401
from .report import ReportCapture, shape
from .trace import RECORDER, Tracer, logs_dir

# The one runtime route a part is built and published by. Its setup modules are imported now, for the same reason.
registry = importlib.import_module(".engine.registry", __name__)
registry.import_setups()

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.SWITCH]

# Integration-wide settings come from configuration.yaml:
#   kitbash:
#     dev_mode: true    # dev trace in the marker's logs_dir, else <config>/kitbash/logs; default off
CONFIG_SCHEMA = vol.Schema(
    {DOMAIN: vol.Schema({vol.Optional(CONF_DEV_MODE, default=False): cv.boolean})},
    extra=vol.ALLOW_EXTRA,
)

# A kitbash 0.1 entry (kind ``fan`` or ``ceiling_fan``) on its card; Configure says the same (``old_entry``).
_OLD_ENTRY = "This entry is from kitbash 0.1 and cannot load in this version. Delete it and add the device again."

MODELS = {
    KIND_DEVICE: "Assembled device",
    **(_dev_legacy.MODELS if _dev_legacy else {}),
}


@dataclass
class KitbashRuntime:
    """What a loaded entry holds. ``driver`` is None until published."""

    driver: KitbashDriver | None = None
    accessory: KitbashAccessory | None = None
    # The options the served accessory stands for: what it was built from, then each name Kitbash wrote into the
    # entry itself (names.py). The update listener reloads only for options other than these, or another title.
    options: dict | None = None
    title: str | None = None


type KitbashConfigEntry = ConfigEntry[KitbashRuntime]


def _persist_path(hass: HomeAssistant, entry_id: str) -> str:
    return hass.config.path(STORAGE_DIR, PERSIST_FILE_TEMPLATE.format(entry_id=entry_id))


def _refuse_unloaded_parts(title: str, parts: list[dict]) -> None:
    """Refuse a device holding a part of no registered type, naming the part and its kind."""
    for part in parts:
        if registry.find(part["kind"]) is None:
            raise ConfigEntryError(
                f"{title}: {part['name']!r} is a {part['kind']}, which this version of Kitbash does not load"
            )


def _build_model(hass: HomeAssistant, entry: ConfigEntry) -> object:
    """Turn the entry's data/options into a pure model, or raise ConfigEntryError."""
    kind = entry.data.get(CONF_KIND)
    options = entry.options
    try:
        if kind == KIND_DEVICE:
            # Where it is published. HomeKit is the only output, and an entry saved before the Add flow wrote
            # one has none: both load exactly as before. Another value is not handled yet.
            output = entry.data.get(CONF_OUTPUT, OUTPUT_HOMEKIT)  # noqa: F841
            parts = validate_device(options)
            # Only the registered types' parts load: an older kind is refused on the entry card.
            _refuse_unloaded_parts(entry.title, parts)
            # Each part is built as the device publishes it: a Switch among
            # Switches and Outlets alone is built as an Outlet; the stored part keeps its kind.
            from .types import published_kinds

            published = published_kinds(part["kind"] for part in parts)
            return DeviceModel(entry.title, options["primary"], tuple(
                (part, _build_model(hass, SimpleNamespace(data={CONF_KIND: kind},
                    options=component_options(kind, part["options"]) if part.get("single_service") or part.get("basic_profile") else part["options"],
                    title=part["name"]))) for part, kind in zip(parts, published, strict=True)))
        # A part of a registered type: its setup module reads Home Assistant and builds the model.
        if registry.find(kind) is not None:
            return registry.build_part(hass, kind, entry.title, options)
        # The dev kinds come last: the name is read only for a kind no branch above took.
        if kind in _LEGACY_KINDS:
            return _dev_legacy.build_model(hass, entry)
    except (ModelError, BarebonesError) as err:
        raise ConfigEntryError(f"{entry.title}: {err}") from err
    if kind in (KIND_FAN, KIND_CEILING_FAN):
        raise ConfigEntryError(_OLD_ENTRY)
    raise ConfigEntryError(f"unknown accessory kind {kind!r}")


def _make_accessory(
    hass: HomeAssistant,
    driver: KitbashDriver,
    model: object,
    entry_id: str,
    model_name: str,
    trace: Tracer,
) -> KitbashAccessory:
    """The one dispatch rule: a registered type's model is the generic accessory, a device is the composer."""
    if registry.publisher(model) is not None:
        return GenericAccessory(hass, driver, model, entry_id, trace=trace)
    if isinstance(model, DeviceModel):
        return DeviceAccessory(hass, driver, model, entry_id, _make_accessory, MODELS, trace)
    # The dev kinds last: the name is read only for a model no branch above took.
    if _dev_legacy is not None:
        accessory = _dev_legacy.make_accessory(hass, driver, model, entry_id, model_name, trace)
        if accessory is not None:
            return accessory
    raise TypeError(f"no accessory for {type(model).__name__}")


def _make_driver(
    hass: HomeAssistant,
    entry: ConfigEntry,
    advertised: list[str],
    async_zc: zeroconf.HaAsyncZeroconf,
    uuid: str,
) -> tuple[KitbashDriver, bool]:
    """Build the driver and load its persisted state. Runs in the executor.

    Returns the driver and whether state was loaded from disk (i.e. this is not
    the entry's first ever start).
    """
    persist_file = _persist_path(hass, entry.entry_id)
    # Listen on every interface, as HA's own bridge does; advertise the
    # addresses the network integration says are reachable.
    bind = ["0.0.0.0", "::"] if socket.has_ipv6 else ["0.0.0.0"]
    driver = KitbashDriver(
        hass,
        entry.entry_id,
        entry.title,
        loop=hass.loop,
        address=bind,
        port=entry.data[CONF_PORT],
        persist_file=persist_file,
        advertised_address=advertised,
        async_zeroconf_instance=async_zc,
        zeroconf_server=f"{uuid}-kitbash.local.",
    )
    if os.path.exists(persist_file):
        driver.load()
        return driver, True
    return driver, False


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Read the integration-wide YAML settings (none are required)."""
    yaml_conf = config.get(DOMAIN) or {}
    hass.data.setdefault(DOMAIN, {})[DATA_DEV_MODE] = bool(yaml_conf.get(CONF_DEV_MODE, False))
    hass.http.register_view(KitbashPairingQRView)
    if hass.data[DOMAIN][DATA_DEV_MODE]:
        try:
            path = await hass.async_add_executor_job(_open_dev_trace, hass.config.path)
        except (OSError, ValueError) as err:  # a trace never stops kitbash (ValueError: a NUL in the marker's path)
            _LOGGER.warning("Kitbash dev mode is on, but the trace could not be opened: %s", err)
        else:
            _LOGGER.info("Kitbash dev mode is on; tracing to %s", path)
    capture = ReportCapture(
        hass, labels=[*MODELS.values(), *(type_.label for type_ in registry.types())]
    )
    hass.data[DOMAIN][DATA_REPORT] = capture
    await capture.async_setup()
    return True


def _open_dev_trace(config_path) -> str:
    """Blocking: the dev trace file, in the live copy's marker's ``logs_dir``, else ``<config>/kitbash/logs``."""
    try:
        with open(os.path.join(os.path.dirname(__file__), ".dev-install"), encoding="utf-8") as file:
            marker = file.read()
    except (OSError, ValueError):  # ValueError: a marker that is not UTF-8
        marker = None
    return RECORDER.open_dev(logs_dir(config_path, marker))


def _check_kind(kind) -> None:
    """Refuse every entry kind but ``device`` and the dev kinds, before anything is set up; a kitbash 0.1 entry
    (``fan``, ``ceiling_fan``) is told what to do."""
    if kind in (KIND_FAN, KIND_CEILING_FAN):
        raise ConfigEntryError(_OLD_ENTRY)
    if kind not in (KIND_DEVICE, *_LEGACY_KINDS):
        raise ConfigEntryError(f"unknown accessory kind {kind!r}")


def _check_parts(entry) -> None:
    """Refuse a ``device`` entry holding a part of no registered type before anything is set up, as ``_check_kind``
    refuses a kind. At Home Assistant's start publishing waits for the start and an error there is only logged, so this
    is what puts that refusal on the entry's card. A device ``validate_device`` refuses is left to ``_build_model``."""
    if entry.data.get(CONF_KIND) != KIND_DEVICE:
        return
    try:
        parts = validate_device(entry.options)
    except ModelError:
        return
    _refuse_unloaded_parts(entry.title, parts)


async def async_setup_entry(hass: HomeAssistant, entry: KitbashConfigEntry) -> bool:
    """Register the entry and publish its accessory once Home Assistant is up.

    Publishing waits for EVENT_HOMEASSISTANT_STARTED (as HA's bridge does) so
    the source entities are loaded and the accessory shape -- a fan's speed
    step, a light's brightness -- is read from live state, not guessed.
    """
    _check_kind(entry.data.get(CONF_KIND))
    _check_parts(entry)

    entry.runtime_data = KitbashRuntime()
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        manufacturer=MANUFACTURER,
        model=MODELS[entry.data[CONF_KIND]],
        name=entry.title,
        sw_version=VERSION,
    )
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    if hass.is_running:
        await _async_publish(hass, entry)
        return True

    async def _at_started(_: HomeAssistant) -> None:
        try:
            await _async_publish(hass, entry)
        except Exception:  # noqa: BLE001 - nothing upstream to raise to
            _LOGGER.exception("%s: could not publish the HomeKit accessory", entry.title)

    entry.async_on_unload(async_at_started(hass, _at_started))
    return True


async def _async_publish(hass: HomeAssistant, entry: KitbashConfigEntry) -> None:
    """Build the driver and accessory and start serving."""
    # Taken before the build: an options change while this runs is not these options, and reloads.
    entry.runtime_data.options = deepcopy(dict(entry.options))
    entry.runtime_data.title = entry.title
    model = _build_model(hass, entry)

    advertised = await network.async_get_announce_addresses(hass)
    async_zc = await zeroconf.async_get_async_instance(hass)
    uuid = await instance_id.async_get(hass)
    driver, loaded = await hass.async_add_executor_job(
        _make_driver, hass, entry, advertised, async_zc, uuid
    )

    # Load the entry's instance-id allocations before anything is built: the
    # accessory hands every service and characteristic to the manager as it is
    # added, and the manager answers out of this.
    iid_storage = KitbashIIDStorage(hass, entry.entry_id)
    await iid_storage.async_initialize()
    driver.iid_storage = iid_storage

    trace = Tracer(entry.title, RECORDER)
    driver.kitbash_options = dict(entry.options)
    recovery_storage = RecoveryStorage(hass, entry.entry_id)
    await recovery_storage.async_initialize({"kind": entry.data[CONF_KIND], "options": dict(entry.options)})
    driver.kitbash_recovery_storage = recovery_storage
    if isinstance(model, DeviceModel):
        await prepare_components(hass, driver, entry, model)
    accessory = _make_accessory(
        hass, driver, model, entry.entry_id, MODELS[entry.data[CONF_KIND]], trace
    )
    # Names given in the Home app outlive the rebuild -- see names.py.
    name_storage = KitbashNameStorage(hass, entry.entry_id)
    await name_storage.async_initialize()
    name_storage.bind(accessory, paired=driver.state.paired, rename=_entry_renamer(hass, entry, accessory))
    driver.name_storage = name_storage
    # Bypass driver.add_accessory: it does file I/O in the caller's thread, and
    # the load/persist is handled in _make_driver and below instead.
    driver.accessory = accessory
    # The report's vocabulary first, so the record below and HomeKit's first fetch are masked with this entry's names.
    if (capture := hass.data.get(DOMAIN, {}).get(DATA_REPORT)) is not None:
        capture.refresh(entry.entry_id, accessory, model.entity_ids)
    if trace.enabled:
        trace.event(
            "published",
            type=MODELS[entry.data[CONF_KIND]],
            port=entry.data[CONF_PORT],
            entities=list(model.entity_ids),
            shape=shape(accessory),
            paired=driver.state.paired,
        )
    # Every id this shape needed is now allocated; keep them for the next one.
    iid_storage.async_save()

    try:
        await driver.async_start()
    except OSError as err:
        await accessory.stop()
        raise ConfigEntryNotReady(
            f"cannot start HAP server on port {entry.data[CONF_PORT]}: {err}"
        ) from err
    if not loaded:
        await hass.async_add_executor_job(driver.persist)

    if isinstance(model, DeviceModel):
        await cleanup_components(hass, entry.entry_id, [part["id"] for part, _ in model.parts])
    entry.runtime_data.driver = driver
    entry.runtime_data.accessory = accessory

    async def _async_stop(_: Event) -> None:
        await driver.async_stop()

    entry.async_on_unload(
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _async_stop)
    )

    if driver.state.paired:
        async_dismiss_setup_message(hass, entry.entry_id)
    else:
        async_show_setup_message(
            hass, entry.entry_id, entry.title, driver.state.pincode, accessory.xhm_uri()
        )
    _LOGGER.info(
        "%s published as a HomeKit %s on port %s from %s",
        entry.title,
        MODELS[entry.data[CONF_KIND]].lower(),
        entry.data[CONF_PORT],
        ", ".join(model.entity_ids) or "no entity at all (its state lives in memory)",
    )


def _entry_renamer(hass: HomeAssistant, entry: KitbashConfigEntry, accessory: KitbashAccessory):
    """The name store's ``rename`` hook: a kept Home rename of a device's accessory becomes that accessory's
    name in the entry, when ``names.renamed_options`` says the entry takes it, with no reload: the accessory is
    serving and the characteristic already holds the name. Each service is found through the component that owns it
    (its driver's ``kitbash_component_id`` is the accessory's id). Returns whether the entry took the name."""
    owners = {}
    for component in getattr(accessory, "components", ()):
        identity = getattr(component.driver, "kitbash_component_id", None)
        if identity is None:
            continue
        for service in component.services:
            owners[service_key(service)] = (identity, component.trace)

    @callback
    def _rename(key: str, name: str) -> bool:
        owner = owners.get(key)
        if owner is None:
            return False
        options = renamed_options(entry.options, owner[0], name)
        if options is None:
            return False
        # Set before the update, so the listener it starts sees these options and does not reload.
        entry.runtime_data.options = deepcopy(options)
        hass.config_entries.async_update_entry(entry, options=options)
        owner[1].event("name_saved", name=name)
        return True

    return _rename


async def _async_update_listener(hass: HomeAssistant, entry: KitbashConfigEntry) -> None:
    """The entry changed: rebuild the accessory, unless it is still what the accessory stands for (a name Kitbash
    wrote into the entry itself, names.py): the same options and the same title."""
    runtime = getattr(entry, "runtime_data", None)
    if (runtime is not None and runtime.options is not None and dict(entry.options) == runtime.options
            and entry.title == runtime.title):
        return
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: KitbashConfigEntry) -> bool:
    """Stop the driver. Pairings stay on disk for the next load."""
    # HA's shared zeroconf ignores async_close, so stopping the driver does not
    # take the rest of Home Assistant's mDNS down with it.
    if (driver := entry.runtime_data.driver) is not None:
        await driver.async_stop()
        if (name_storage := getattr(driver, "name_storage", None)) is not None:
            # A reload builds a new store straight away; it must read this one.
            await name_storage.async_flush()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Entry deleted: forget the pairing so a re-add starts clean."""
    async_dismiss_setup_message(hass, entry.entry_id)
    if (capture := hass.data.get(DOMAIN, {}).get(DATA_REPORT)) is not None:
        # The last entry gone takes the last Report Log switch with it: the report stops.
        await capture.async_entry_removed(entry.entry_id)
    if entry.data.get(CONF_KIND) == KIND_DEVICE:
        await cleanup_components(hass, entry.entry_id)
        for part in entry.options.get("accessories", []):
            component_id = f"{entry.entry_id}.{part['id']}"
            await FanDirectionStorage(hass, component_id).async_remove()
            await RecoveryStorage(hass, component_id).async_remove()
    await KitbashIIDStorage(hass, entry.entry_id).async_remove()
    await KitbashNameStorage(hass, entry.entry_id).async_remove()
    await FanDirectionStorage(hass, entry.entry_id).async_remove()
    await RecoveryStorage(hass, entry.entry_id).async_remove()
    path = _persist_path(hass, entry.entry_id)

    def _remove() -> None:
        try:
            os.remove(path)
        except FileNotFoundError:
            pass

    await hass.async_add_executor_job(_remove)
