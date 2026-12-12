"""The Switch type's HomeKit shape: one primary Switch with ``On`` (the dev Switch's, ``766cb4a``).

``On`` reads the source's on/off and writes its own ``turn_on`` / ``turn_off`` (the Outlet's ``On`` row). The category
is SWITCH (8), the device's when the Switch is its primary. A Switch the device publishes as an Outlet
(``types.published_kinds``) is built as the Outlet's model and published by the Outlet's declaration instead.

``MOMENTARY``: the same Switch over a momentary source (``const.MOMENTARY_DOMAINS``, ``types.type_for``): ``On`` is
the ``Momentary`` unit's (``homekit/behaviours.py``), never read, a tap On pressing or running the source and going back
Off after 5 s, as HA's bridge's "activate only" switch. Same ``type_id``, category and service.

``PRESET``: the same Switch over one option of a dropdown or one preset of a climate or a fan (a model carrying
``option``, ``types.type_for``): ``On`` is a ``RULE`` row read and written by ``presets.py`` (Plan D). ``preset_service``
and ``PRESET_UNITS`` are shared with the Outlet's ``PRESET`` (second read 8), so a preset published as an Outlet never
sends ``turn_on``; ``PRESET_UNITS`` keeps a fan's last speed with no preset (``presets.LastSpeed``, R15), handed to the
write as the row's ``owner``.
"""

from __future__ import annotations

from ...const import CONF_POWER
from ...homekit.declaration import BEHAVIOUR, ON_OFF, RULE, Declaration, Row, ServiceDecl
from .presets import LastSpeed
from .presets import read as preset_read
from .presets import write as preset_write

DECLARATION = Declaration(
    type_id="switch",
    category="SWITCH",
    services=(
        ServiceDecl(
            "Switch",
            rows=(Row("On", ON_OFF, "entity_id", CONF_POWER, attr="char_control"),),
            primary=True,
            uid=CONF_POWER,
            attr="service",
            setter="_set_chars",
        ),
    ),
)

MOMENTARY = Declaration(
    type_id="switch",
    category="SWITCH",
    services=(
        ServiceDecl(
            "Switch",
            # The unit's: no recovery part (a restart never restores an On); "No Response" is the unit's ``fault``.
            rows=(Row("On", BEHAVIOUR, "entity_id", CONF_POWER, attr="char_control", recovery=False),),
            primary=True,
            uid=CONF_POWER,
            attr="service",
            setter="_set_chars",
        ),
    ),
    behaviours=(("Momentary", CONF_POWER, "_momentary"),),
)


def preset_service(service: str, extra: tuple = ()) -> ServiceDecl:
    """A preset switch's service (``service``: "Switch" or "Outlet", ``extra``: rows after ``On``): ``On`` read and
    written by ``presets.read`` / ``presets.write``; its recovery part has no attribute, so a ``None`` preset reads Off
    and only ``unknown`` keeps the last value."""
    return ServiceDecl(
        service,
        rows=(Row("On", RULE, "entity_id", CONF_POWER, attr="char_control", seed=False, read=preset_read,
                  write=preset_write), *extra),
        primary=True,
        uid=CONF_POWER,
        attr="service",
        setter="_set_chars",
    )


# A fan's last speed with no preset, for "Back to regular speed" (R15): the ``On`` row's owner.
PRESET_UNITS = ((LastSpeed, CONF_POWER, "_last_speed"),)

PRESET = Declaration(type_id="switch", category="SWITCH", services=(preset_service("Switch"),),
                     behaviours=PRESET_UNITS)
