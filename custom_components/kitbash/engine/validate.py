"""Pure validation of a saved device: ``validate_device`` and ``clean_name``, moved
unchanged from ``device.py``, which re-exports both under their names. Imports only ``const`` and ``model``, so the
tests and the release-tree guard import it with no Home Assistant, voluptuous or HAP-python. The HomeKit limit
(``validate_service_count``) is a HomeKit rule and stays in ``device_hap.py``.
"""

from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

from ..const import (
    CONF_ACCESSORIES,
    CONF_PRIMARY,
    DEVICE_ACCESSORY_KINDS,
    MAX_ACCESSORIES,
    MAX_NAME_LENGTH,
)
from ..model import ModelError


def clean_name(value: Any) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > MAX_NAME_LENGTH:
        raise ModelError("bad_device_name", f"Enter a name of 1–{MAX_NAME_LENGTH} characters")
    return value.strip()


def validate_device(options: dict) -> list[dict]:
    raw = options.get(CONF_ACCESSORIES)
    if not isinstance(raw, list) or not raw:
        raise ModelError("empty_device", "Add at least one accessory")
    if len(raw) > MAX_ACCESSORIES:
        raise ModelError("too_many_accessories", "Too many accessories")
    ids: set[str] = set()
    names: set[str] = set()
    for part in raw:
        if (not isinstance(part, dict) or part.get("kind") not in DEVICE_ACCESSORY_KINDS
                or not isinstance(part.get("options"), dict)):
            raise ModelError("unsupported_accessory", "Invalid accessory definition")
        identity = part.get("id")
        if not isinstance(identity, str) or not re.fullmatch(r"[a-f0-9]{32}", identity) or identity in ids:
            raise ModelError("invalid_accessory_id", "Invalid or duplicate accessory identity")
        ids.add(identity)
        name = clean_name(part.get("name"))
        if name.casefold() in names:
            raise ModelError("duplicate_accessory_name", "Use a different name for each accessory")
        names.add(name.casefold())
    if options.get(CONF_PRIMARY) not in ids:
        raise ModelError("missing_primary", "Choose the primary accessory")
    return deepcopy(raw)
