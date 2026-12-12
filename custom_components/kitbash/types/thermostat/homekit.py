"""The Thermostat type's HomeKit shape: one primary Thermostat service, Name only, unique id ``thermostat``.

Pure data; the rules it names are ``rules.py``'s and the units ``units.py``'s. The instance ids are pinned (golden
Lx3): HAP-python's five required characteristics in its own order, then Name, then the optional rows in row
order (Heat to, Cool to, the two humidities), as ``ExtendedAccessoryHAP`` asked for them at ``1ba329c``. Rows are in
that class's read order (temperature, setpoint, mode, the thresholds, the humidities), which is the recovery
parts' order; the current state and the display units hold no part. Every update re-reads every row from its
live state (a mode select's change moves the mode); a row whose write sent a call is not re-read until its own
entity reports (the generic's hold).

A batch is written as ``ExtendedAccessoryHAP._set_chars`` wrote it at ``1ba329c``: the mode first (Off ends the
batch: ``head``), then Heat to and Cool to together (Auto's level, or one climate's pair), then the target, then a
threshold alone, then the humidity; a display-units write and the readings do nothing. Every row's write is a
``rules.py`` rule, sent at once, the mode Off included: nothing waits for power or a report.

The in-order send and the power-on repeat: a power switch's compound pick has its mode write
marked ``in_order`` (``rules.write_mode``), so the generic sender sends power, then the Extra command, each awaited;
the shared ``PowerOnRepeat`` unit named in ``behaviours`` sends the Extra command again each second after a tap that
turned the power on, six sends in all. An entry saved with a plain ``on`` / ``off`` is sent as before. A target,
Heat to or Cool to that sends a call during the chain ends it (``chain_enders``): a device of that shape
starts its own mode when its target is set.
"""

from __future__ import annotations

from ...const import CONF_LEVELS
from ...homekit.declaration import RULE, Declaration, Joint, Row, ServiceDecl
from . import rules
from .units import CapabilityReload, LevelIndex, ModeSent

MODE_ROLE = "hvac_mode"


def _reading(char, role, read, attribute, native=("climate",), write=rules.no_write, **kwargs):
    """A row read by a rule from ``bindings[role]``; a part whose validator is its live read."""
    return Row(char, RULE, "bindings", role, read=read, attribute=attribute, native=native,
               validator="_valid_live", write=write, **kwargs)


def _setting(char, role, read, attribute, seed, **kwargs):
    """A setting: a reading the Home app writes, sent at once whatever the mode."""
    return _reading(char, role, read, attribute, seed=seed, **kwargs)


DECLARATION = Declaration(
    type_id="thermostat",
    category="THERMOSTAT",
    services=(
        ServiceDecl(
            "Thermostat",
            rows=(
                _reading("CurrentTemperature", "temperature", rules.read_temperature, "current_temperature"),
                _setting(rules.TARGET, "setpoint", rules.read_target, "temperature", rules.target_seed,
                         props=rules.target_props, off_grid=rules.dial_grid, write=rules.write_target),
                _reading(rules.MODE, MODE_ROLE, rules.read_mode, None, native=(),
                         valid_values=rules.mode_values, write=rules.write_mode),
                Row("CurrentHeatingCoolingState", RULE, "", "current", recovery=False, derive=rules.current_state,
                    depends=rules.current_depends, inactive=(rules.MODE,), write=rules.no_write),
                Row("TemperatureDisplayUnits", RULE, "", "units", seed=rules.display_units, recovery=False,
                    write=rules.no_write),
                # Published with a source, or with Auto's levels (then seeded and pushed by the level unit).
                _setting(rules.HEATING, "heating", rules.read_temperature, "target_temp_low", 20,
                         props=rules.threshold_props, off_grid=rules.level_grid, present_if="levels",
                         owner=CONF_LEVELS, write=rules.write_threshold),
                _setting(rules.COOLING, "cooling", rules.read_temperature, "target_temp_high", 20,
                         props=rules.threshold_props, off_grid=rules.level_grid, present_if="levels",
                         owner=CONF_LEVELS, write=rules.write_threshold),
                _reading("CurrentRelativeHumidity", "humidity", rules.read_humidity, "current_humidity",
                         native=("climate", "humidifier")),
                _setting("TargetRelativeHumidity", "humidity_target", rules.read_humidity, "humidity", 45,
                         native=("climate", "humidifier"), write=rules.write_humidity),
            ),
            primary=True,
            unique_id="thermostat",
            name_chars=("Name",),
            attr="service",
            setter="_set_chars",
            head=rules.MODE,
        ),
    ),
    off_wins=True,
    order=(rules.MODE, Joint((rules.HEATING, rules.COOLING), rules.write_thresholds, owner=CONF_LEVELS),
           rules.TARGET, rules.HEATING, rules.COOLING, "TargetRelativeHumidity"),
    # The reload first: a climate that changed its capabilities reads nothing until the entry is rebuilt. The
    # power-on repeat is the shared unit, named so the mode row's in-order send reaches it.
    behaviours=((CapabilityReload, "thermostat", "_capability_reload"), (ModeSent, MODE_ROLE, "_mode_sent_unit"),
                ("PowerOnRepeat", MODE_ROLE, "_power_on_repeat"), (LevelIndex, CONF_LEVELS, "_level_index")),
    service_count=1,
    extra_parts=rules.recovery_parts,
    reread=True,
    # A target or marker set during a power-on chain ends it: the device starts its own mode then. The Level
    # knob is a level, not a temperature: its handles write through the ``Joint``, which takes no row then.
    chain_enders=(rules.TARGET, rules.HEATING, rules.COOLING),
)
