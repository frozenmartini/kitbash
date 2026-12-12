"""The Report Log capture: one per Home Assistant, driven by every entry's Report Log switch.

While the switch is on, every record the recorder (``trace.py``) takes is masked (``report_mask.py``) and written to
an episode file (``report_log.py``) in ``reports/`` beside this file. The episode is kept in a ``Store``
(``kitbash.report``), so a restart carries on in the same file with a second header. Every file begins with a header:
Home Assistant's version and install type, every custom component's version, kitbash's own, each entry's settings,
the shapes already published and kitbash's repair issues, masked like every other line.

The capture is install-wide: one file, whichever switch turned it on, and every switch shows the same state. Disk I/O
runs in the executor or on the recorder's writer thread, never on the event loop.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable, Mapping
import json
import logging
import os
import re
from typing import Any

from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE, Platform, __version__ as HA_VERSION
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er, issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.helpers.system_info import async_get_system_info
from homeassistant.loader import async_get_custom_components

from . import const
from .const import CONF_KIND, CONF_PORT, DATA_DEV_MODE, DOMAIN, REPORT_STORE_KEY, REPORTS_DIRNAME
from .report_log import ReportLog
from .report_mask import NAME_CHARS, Masker
from .trace import NEVER_KEYS, RECORDER, Recorder, _now

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1
# kitbash's own warnings and errors go into the report; HAP-python's never do.
LOG_SOURCE = f"custom_components.{DOMAIN}"
# Services every accessory carries; not part of its shape.
INFO_SERVICES = frozenset({"AccessoryInformation", "HAPProtocolInformation"})
# Entity domains ``Platform`` does not list (it holds the entity platforms only): the helpers and core entities. Kitbash
# takes ``input_boolean`` sources, and any of them can turn up in an entry's options or a warning's text.
HELPER_DOMAINS = frozenset({
    "alert", "automation", "counter", "group", "input_boolean", "input_button", "input_datetime", "input_number",
    "input_select", "input_text", "person", "plant", "schedule", "script", "sun", "tag", "timer", "zone",
})
_ENTITY_ID = re.compile(r"^([a-z0-9_]+)\.[a-z0-9_]+$")

_VERSION: list[str | None] = []  # kitbash's manifest version, read once


def reports_dir() -> str:
    """The folder episode files are written to: ``reports/`` beside this file (choice b)."""
    return os.path.join(os.path.dirname(__file__), REPORTS_DIRNAME)


def _read_version() -> str | None:
    """Blocking: kitbash's version from its manifest."""
    try:
        with open(os.path.join(os.path.dirname(__file__), "manifest.json"), encoding="utf-8") as file:
            manifest = json.load(file)
    except (OSError, ValueError):
        return None
    version = manifest.get("version") if isinstance(manifest, dict) else None
    return version if isinstance(version, str) else None


def services(accessory: Any) -> list[Any]:
    """Every service of a published accessory: across the components of a ``DeviceAccessory``, else its own."""
    components = getattr(accessory, "components", None)
    holders = components if components else [accessory]
    return [service for holder in holders for service in getattr(holder, "services", ())]


def shape(accessory: Any) -> list[dict[str, Any]]:
    """The published shape: ``[{"service", "chars": [names]}]``, the information services left out."""
    return [
        {"service": service.display_name, "chars": [char.display_name for char in service.characteristics]}
        for service in services(accessory)
        if service.display_name not in INFO_SERVICES
    ]


def _entity_ids_in(value: Any, domains: frozenset[str], found: set[str]) -> set[str]:
    """Every string in ``value`` (at any depth) shaped like an entity id of an HA entity domain."""
    if isinstance(value, str):
        match = _ENTITY_ID.match(value)
        if match and match.group(1) in domains:
            found.add(value)
    elif isinstance(value, Mapping):
        for item in value.values():
            _entity_ids_in(item, domains, found)
    elif isinstance(value, (list, tuple, set, frozenset)):
        for item in value:
            _entity_ids_in(item, domains, found)
    return found


def _kind_strings() -> set[str]:
    """kitbash's kind strings (``const.KIND_*``)."""
    return {value for name, value in vars(const).items() if name.startswith("KIND_") and isinstance(value, str)}


class _LogHandler(logging.Handler):
    """A record of kitbash's own logger at WARNING and above becomes a ``log`` report record."""

    def __init__(self, recorder: Recorder) -> None:
        super().__init__(logging.WARNING)
        self._recorder = recorder

    def emit(self, record: logging.LogRecord) -> None:
        # A warning the writer logs while writing (a full disk) would be queued to the same failing file, fail and warn
        # again, for ever: what goes wrong with the report itself stays in Home Assistant's log only.
        if self._recorder.on_writer_thread():
            return
        try:
            text = record.getMessage()
        except Exception:  # noqa: BLE001 - a bad format never raises into the caller
            text = f"{record.msg} {record.args!r}"
        self._recorder.report_only({
            "t": _now(), "acc": "", "kind": "log", "level": record.levelname, "logger": record.name, "text": text,
        })


class ReportCapture:
    """The one install-wide Report Log, at ``hass.data[DOMAIN][DATA_REPORT]``."""

    def __init__(self, hass: HomeAssistant, labels: Iterable[str] = (), recorder: Recorder | None = None) -> None:
        self.hass = hass
        self._recorder = recorder if recorder is not None else RECORDER
        self._labels = frozenset(label for label in labels if isinstance(label, str))
        self._store: Store = Store(hass, STORE_VERSION, REPORT_STORE_KEY)
        self._log = ReportLog(reports_dir())
        self._masker: Masker | None = None
        self._listeners: list[Callable[[], None]] = []
        self._sources: dict[str, frozenset[str]] = {}
        # Each current entry's accessory as last published: ``runtime_data.accessory`` is set only once the driver has
        # started, so entries publishing together would otherwise drop each other's names from the vocabulary.
        self._published: dict[str, Any] = {}
        # The entry whose switch started the episode: its title is written in the clear (owner, 2026-11-12).
        self._focus: str | None = None
        self._lock = asyncio.Lock()
        self._handler = _LogHandler(self._recorder)
        self._unsub_final_write: Callable[[], None] | None = None

    # -- state, for the switches --
    @property
    def active(self) -> bool:
        return self._log.active

    @property
    def file(self) -> str | None:
        """The current part's base name, or None."""
        path = self._log.path
        return os.path.basename(path) if path and self._log.active else None

    @callback
    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Call ``listener`` on every switch-on and switch-off; returns the remover."""
        self._listeners.append(listener)

        @callback
        def _remove() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return _remove

    @callback
    def _notify(self) -> None:
        for listener in list(self._listeners):
            listener()

    # -- the lifecycle --
    async def async_setup(self) -> None:
        """At kitbash's setup: register the stop handler, and carry on an episode the Store holds. Never raises."""
        if self._unsub_final_write is None:
            self._unsub_final_write = self.hass.bus.async_listen_once(
                EVENT_HOMEASSISTANT_FINAL_WRITE, self._async_final_write)
        try:
            data = await self._store.async_load()
        except Exception as err:  # noqa: BLE001 - an unreadable Store leaves the switch off
            _LOGGER.warning("Report Log could not read its episode, so it stays off: %s: %s", type(err).__name__, err)
            data = None
        stem = data.get("episode") if isinstance(data, dict) else None
        if not stem:
            return
        focus = data.get("focus")
        async with self._lock:
            self._focus = focus if isinstance(focus, str) else None
            try:
                header = await self._async_header("report_resumed")
                header["episode"] = stem
                await self.hass.async_add_executor_job(self._log.resume, stem)
                self._attach(header)
            except Exception as err:  # noqa: BLE001 - a report never fails kitbash's setup
                _LOGGER.warning("Report Log could not carry on, so it was switched off: %s: %s",
                                type(err).__name__, err)
                self._detach()
                self._focus = None
                await self.hass.async_add_executor_job(self._log.stop)
                await self._store.async_save({"episode": None})
        self._notify()

    async def async_start(self, focus: str | None = None) -> None:
        """The switch on: a new episode file, its header first. Already on: nothing.

        ``focus`` is the entry whose switch was turned on: its title is not masked for this episode.
        """
        async with self._lock:
            if self._log.active:
                return
            header = await self._async_header("report_started")
            stem = await self.hass.async_add_executor_job(self._log.start)
            header["episode"] = stem
            self._focus = focus
            self._attach(header)
            await self._store.async_save({"episode": stem, "focus": focus} if focus else {"episode": stem})
        self._notify()

    async def async_stop(self) -> None:
        """The switch off: ``report_stopped`` last, the file let go, the Store cleared."""
        async with self._lock:
            if not self._log.active:
                return
            self._detach(last={"t": _now(), "acc": "", "kind": "report_stopped", "episode": self._log.stem})
            self._focus = None
            await self.hass.async_add_executor_job(self._flush_and_stop)
            await self._store.async_save({"episode": None})
        self._notify()

    async def async_entry_removed(self, entry_id: str) -> None:
        """An entry deleted: forget it. With no kitbash entry left there is no switch to turn the report off, so it
        stops here (``report_stopped`` last, the Store cleared). Never raises: a report never blocks a removal."""
        self._sources.pop(entry_id, None)
        self._published.pop(entry_id, None)
        if any(entry.entry_id != entry_id for entry in self.hass.config_entries.async_entries(DOMAIN)):
            return
        try:
            await self.async_stop()
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Report Log could not stop after the last device was deleted: %s: %s",
                            type(err).__name__, err)

    @callback
    def refresh(self, entry_id: str | None = None, accessory: Any = None, entity_ids: Iterable[str] = ()) -> None:
        """An entry publishes: keep its source entities, and rebuild the vocabulary while the report is on.

        ``accessory`` is the one being published, not yet on its entry's ``runtime_data``.
        """
        if entry_id is not None:
            self._sources[entry_id] = frozenset(entity_ids)
            if accessory is not None:
                self._published[entry_id] = accessory
            current = {entry.entry_id for entry in self.hass.config_entries.async_entries(DOMAIN)}
            for gone in [key for key in self._published if key not in current]:
                del self._published[gone]  # a removed entry's accessory is not kept alive
        if self._log.active:
            self._masker = self._build_masker(accessory)

    async def _async_final_write(self, _event: Event) -> None:
        """Home Assistant stops: everything queued written, files closed; the Store keeps the episode."""
        logging.getLogger(LOG_SOURCE).removeHandler(self._handler)
        await self.hass.async_add_executor_job(self._close_all)

    # -- executor jobs --
    def _flush_and_stop(self) -> None:
        self._recorder.flush()
        self._log.stop()

    def _close_all(self) -> None:
        # The recorder first: it drops the sink and drains its queue into the still-open file. Closing the file
        # first would let a record still queued open it again (``write_line`` re-opens while the episode stands).
        self._recorder.flush()
        self._recorder.close()
        self._log.close()

    # -- the sink --
    @callback
    def _attach(self, header: dict[str, Any]) -> None:
        """The masker, then the sink with the header queued first, then the log handler."""
        self._masker = self._build_masker()
        self._recorder.set_report_sink(self._sink, first=header)
        logging.getLogger(LOG_SOURCE).addHandler(self._handler)

    @callback
    def _detach(self, last: dict[str, Any] | None = None) -> None:
        """The log handler off, then the sink off with ``last`` queued in the same step, so nothing lands after it."""
        logging.getLogger(LOG_SOURCE).removeHandler(self._handler)
        self._recorder.set_report_sink(None, last=last)

    def _sink(self, record: dict[str, Any]) -> None:
        """The writer thread: one masked line. A no-op once the episode has stopped."""
        masker = self._masker
        if masker is None:
            return
        line = json.dumps(masker.record(record), ensure_ascii=False)
        self._log.write_line(line)

    # -- the vocabulary --
    @callback
    def _build_masker(self, extra_accessory: Any = None) -> Masker:
        hass = self.hass
        domains = frozenset(platform.value for platform in Platform) | HELPER_DOMAINS
        names: set[str] = set()
        entity_ids: set[str] = set()
        exempt: set[str] = set(self._labels) | _kind_strings()
        shown: set[str] = set()
        accessories = [extra_accessory] if extra_accessory is not None else []
        for entry in hass.config_entries.async_entries(DOMAIN):
            names.add(entry.title)
            if entry.entry_id == self._focus and isinstance(entry.title, str):
                shown.add(entry.title)
            parts = entry.options.get("accessories") if isinstance(entry.options, Mapping) else None
            for part in parts if isinstance(parts, list) else ():
                if isinstance(part, Mapping) and isinstance(part.get("name"), str):
                    names.add(part["name"])
            entity_ids |= self._sources.get(entry.entry_id, frozenset())
            _entity_ids_in(dict(entry.options), domains, entity_ids)
            accessory = getattr(getattr(entry, "runtime_data", None), "accessory", None)
            if accessory is None:
                accessory = self._published.get(entry.entry_id)
            if accessory is not None and accessory is not extra_accessory:
                accessories.append(accessory)
        entities = er.async_get(hass)
        devices = dr.async_get(hass)
        for entity_id in entity_ids:
            row = entities.async_get(entity_id)
            if row is None:
                continue
            names.update((row.name, row.original_name))
            device = devices.async_get(row.device_id) if row.device_id else None
            if device is not None:
                names.update((getattr(device, "name", None), getattr(device, "name_by_user", None)))
        for accessory in accessories:
            for service in services(accessory):
                exempt.add(service.display_name)
                for char in service.characteristics:
                    exempt.add(char.display_name)
                    if char.display_name in NAME_CHARS and isinstance(char.value, str):
                        names.add(char.value)
        names.discard(None)
        return Masker(names=names, entity_ids=entity_ids, domains=domains, exempt=exempt, never=NEVER_KEYS,
                      shown=shown)

    # -- the header --
    async def _async_header(self, event: str) -> dict[str, Any]:
        """The first line of an episode file; ``episode`` is filled in by the caller once the file has its name."""
        hass = self.hass
        if not _VERSION:
            _VERSION.append(await hass.async_add_executor_job(_read_version))
        try:
            install = (await async_get_system_info(hass)).get("installation_type")
        except Exception:  # noqa: BLE001 - a header field never stops the report
            _LOGGER.debug("Report Log header: no system info", exc_info=True)
            install = None
        try:
            custom = {
                domain: (str(integration.version) if integration.version is not None else None)
                for domain, integration in (await async_get_custom_components(hass)).items()
            }
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Report Log header: no custom components", exc_info=True)
            custom = {}
        entries: list[dict[str, Any]] = []
        published: dict[str, Any] = {}
        for entry in hass.config_entries.async_entries(DOMAIN):
            runtime = getattr(entry, "runtime_data", None)
            driver = getattr(runtime, "driver", None)
            accessory = getattr(runtime, "accessory", None)
            port = entry.data.get(CONF_PORT)
            entries.append({
                "title": entry.title,
                "kind": entry.data.get(CONF_KIND),
                "port": port,
                "state": getattr(entry.state, "value", entry.state),
                "paired": driver.state.paired if driver is not None else None,
                "options": dict(entry.options),
            })
            if driver is not None and accessory is not None:
                # Keyed by the entry's HAP port, never its title: masked titles can read alike (``Garage Fan`` and
                # ``Garden fan`` are both ``G*********``) and one shape would overwrite the other.
                published[str(port if port is not None else entry.entry_id)] = shape(accessory)
        issues = [
            {
                "issue_id": issue.issue_id,
                "severity": str(issue.severity) if issue.severity is not None else None,
                "translation_key": issue.translation_key,
                "is_fixable": issue.is_fixable,
            }
            for issue in ir.async_get(hass).issues.values()
            if issue.domain == DOMAIN
        ]
        return {
            "t": _now(),
            "kind": "header",
            "event": event,
            "episode": None,
            "kitbash": _VERSION[0],
            "ha": HA_VERSION,
            "install": install,
            "dev_mode": bool(hass.data.get(DOMAIN, {}).get(DATA_DEV_MODE)),
            "custom_components": custom,
            "entries": entries,
            "published": published,
            "issues": issues,
        }
