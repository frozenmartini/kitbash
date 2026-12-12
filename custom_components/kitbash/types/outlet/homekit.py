"""The Outlet type's HomeKit shape: one primary Outlet with ``On`` and ``OutletInUse``.

``On`` reads the source's on/off and writes its own ``turn_on`` / ``turn_off`` (the Light's ``On`` row). ``OutletInUse``
is ``true`` and never read (the old outlet strip's, ``hap.py`` at ``1ba329c^`` 879), and answers No Response together
with ``On`` while the source is unavailable: its recovery part is the source's (``extra_parts``), as the strip held
``(On, OutletInUse)`` in one part. The category is OUTLET (7), the device's when the Outlet is its primary.

``MOMENTARY``: the same Outlet over a momentary source (``const.MOMENTARY_DOMAINS``, ``types.type_for``): ``On`` is the
``Momentary`` unit's (``homekit/behaviours.py``), as the Switch's ``MOMENTARY``; ``OutletInUse`` as here.

``PRESET``: a preset switch (a Switch over a dropdown option or a climate preset) that the device publishes as an
Outlet: the Switch's ``preset_service`` as an Outlet with its ``PRESET_UNITS``, ``OutletInUse`` as here.
"""

from __future__ import annotations

from ...const import CONF_POWER
from ...homekit.declaration import BEHAVIOUR, FLAG, ON_OFF, Declaration, Part, Row, ServiceDecl
from ..switch.homekit import PRESET_UNITS, preset_service


def in_use_part(model) -> tuple[Part, ...]:
    """``OutletInUse`` faults with the source: the source's availability is its recovery."""
    return (Part(model.entity_id, CONF_POWER, ("OutletInUse",)),)


DECLARATION = Declaration(
    type_id="outlet",
    category="OUTLET",
    services=(
        ServiceDecl(
            "Outlet",
            rows=(
                Row("On", ON_OFF, "entity_id", CONF_POWER, attr="char_control"),
                # No source: always published, seeded true, never read.
                Row("OutletInUse", FLAG, "", CONF_POWER, attr="char_in_use", seed=True),
            ),
            primary=True,
            uid=CONF_POWER,
            attr="service",
            setter="_set_chars",
        ),
    ),
    extra_parts=in_use_part,
)

MOMENTARY = Declaration(
    type_id="outlet",
    category="OUTLET",
    services=(
        ServiceDecl(
            "Outlet",
            rows=(
                # The unit's: no recovery part (a restart never restores an On); "No Response" is the unit's ``fault``.
                Row("On", BEHAVIOUR, "entity_id", CONF_POWER, attr="char_control", recovery=False),
                Row("OutletInUse", FLAG, "", CONF_POWER, attr="char_in_use", seed=True),
            ),
            primary=True,
            uid=CONF_POWER,
            attr="service",
            setter="_set_chars",
        ),
    ),
    extra_parts=in_use_part,
    behaviours=(("Momentary", CONF_POWER, "_momentary"),),
)

# A preset switch published as an Outlet (Plan D, second read 8): the Switch's preset service as an Outlet, with
# ``OutletInUse`` as here.
PRESET = Declaration(
    type_id="outlet",
    category="OUTLET",
    services=(preset_service("Outlet", (Row("OutletInUse", FLAG, "", CONF_POWER, attr="char_in_use", seed=True),)),),
    extra_parts=in_use_part,
    behaviours=PRESET_UNITS,
)
