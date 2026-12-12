"""The Report Log switch: one per entry, all driving the one install-wide capture (``report.py``).

On starts a new episode file; off ends it. Every switch shows the same state, whichever was turned.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DATA_REPORT, DOMAIN

if TYPE_CHECKING:
    from . import KitbashConfigEntry
    from .report import ReportCapture


async def async_setup_entry(
    hass: HomeAssistant,
    entry: KitbashConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add the entry's Report Log switch."""
    capture = hass.data.get(DOMAIN, {}).get(DATA_REPORT)
    if capture is None:
        return
    async_add_entities([ReportLogSwitch(entry, capture)])


class ReportLogSwitch(SwitchEntity):
    """On: kitbash's records, masked, go to a file in ``reports/``; attribute ``file``: the part being written."""

    _attr_has_entity_name = True
    _attr_name = "Report Log"
    _attr_icon = "mdi:record-rec"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = False

    def __init__(self, entry: KitbashConfigEntry, capture: ReportCapture) -> None:
        self._capture = capture
        self._entry_id = entry.entry_id
        self._attr_unique_id = f"{entry.entry_id}-report_log"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    @property
    def is_on(self) -> bool:
        return self._capture.active

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"file": self._capture.file}

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._capture.async_start(focus=self._entry_id)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._capture.async_stop()

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._capture.add_listener(self._async_changed))

    @callback
    def _async_changed(self) -> None:
        self.async_write_ha_state()
