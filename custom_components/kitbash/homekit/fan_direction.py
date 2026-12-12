"""Remove the fan-direction store an older version saved for an entry or component.

Nothing reads or writes it any more (a direction tap is sent at once, with nothing deferred), so only its
removal is left, for entries and components deleted after an older version ran.
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from ..const import DOMAIN


class FanDirectionStorage:
    """The old store's key: ``kitbash.fan_direction.<entry_id>``."""

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        self.store: Store[dict[str, Any]] = Store(
            hass, 1, f"{DOMAIN}.fan_direction.{entry_id}"
        )

    async def async_remove(self) -> None:
        await self.store.async_remove()
