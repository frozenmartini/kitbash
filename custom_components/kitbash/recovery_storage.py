"""HA Store for the tiles' last values (source-bound readings and taps).

An older file's other keys (its saved commands) are ignored: nothing is replayed after a restart."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .const import DOMAIN


class RecoveryStorage:
    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self.store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.recovery.{entry_id}")
        self.binding: dict[str, Any] = {}
        self.values: dict[str, Any] = {}

    async def async_initialize(self, binding: dict[str, Any]) -> None:
        self.binding = deepcopy(binding)
        raw = await self.store.async_load()
        if isinstance(raw, dict) and raw.get("binding") == self.binding:
            self.values = raw.get("values") if isinstance(raw.get("values"), dict) else {}

    def update(self, values: dict) -> None:
        if values == self.values:
            return
        self.values = deepcopy(values)
        self.store.async_delay_save(self._data, 1)

    def _data(self) -> dict[str, Any]:
        return {"binding": self.binding, "values": self.values}

    async def async_flush(self) -> None:
        await self.store.async_save(self._data())

    async def async_remove(self) -> None:
        await self.store.async_remove()
