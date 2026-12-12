"""Pure control maths: scalar adapters, contact translations, speed, direction and oscillation mappers.

Standard library only. Every function reads plain values or a source object by attribute, so the maths is
pinned by tests that load this file alone. ``controls.py`` re-exports it, and ``model.py`` re-imports the
names it and its callers use, so each name is one object wherever it is imported.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, replace
from decimal import Decimal
from functools import lru_cache
from typing import Any, Mapping

SCALAR_DOMAINS = ("number", "input_number", "select")
OFF_LABELS = (
    "off",
    "disabled",
    "disable",
    "false",
    "0",
    "none",
    "stop",
    "stopped",
    "closed",
    "unlocked",
    "manual",
    "fixed",
)
ON_LABELS = ("on", "enabled", "enable", "true", "1", "open", "locked", "auto", "swing")


def contact_is_open(raw: Any, mapping: Mapping[str, Any] | None = None) -> bool | None:
    """Translate a read-only sensor without guessing detection polarity."""
    if raw is None:
        return None
    value = str(raw)
    normalized = value.strip().casefold()
    if normalized in ("unknown", "unavailable", "none", "null", ""):
        return None
    mapping = mapping or {}
    if "off" in mapping or "on" in mapping:
        if "off" not in mapping or "on" not in mapping:
            return None
        if value == str(mapping["on"]):
            return True
        if value == str(mapping["off"]):
            return False
        return None
    if normalized in ("open", "on", "true", "1"):
        return True
    if normalized in ("closed", "off", "false", "0"):
        return False
    return None


def validate_contact_mapping(mapping: Mapping[str, Any]) -> dict[str, Any]:
    """Two exact raw values; empty mappings retain automatic translation."""
    result = {
        key: str(mapping[key])
        for key in ("off", "on")
        if mapping.get(key) not in (None, "")
    }
    if not result:
        return {}
    if len(result) != 2:
        raise ValueError("Enter both Closed and Open values, or leave both blank")
    if result["off"] == result["on"]:
        raise ValueError("Closed and Open values must be different")
    if any(
        value.strip().casefold() in ("unknown", "unavailable", "none", "null", "")
        for value in result.values()
    ):
        raise ValueError("Missing or unavailable readings cannot mean Open or Closed")
    return result


def numeric_option(option: Any) -> float | None:
    """Accept plain numbers and numbers carrying a unit, such as '72 °F'."""
    match = re.fullmatch(r"\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*[^\d]*", str(option))
    if match is None:
        return None
    value = float(match[1])
    return value if math.isfinite(value) else None


@dataclass(frozen=True)
class ScalarControl:
    domain: str
    minimum: float = 0.0
    maximum: float = 100.0
    step: float = 1.0
    options: tuple[str, ...] = ()
    off_value: float | str | None = None
    on_value: float | str | None = None
    levels: tuple[float | str, ...] = ()

    def with_mapping(self, mapping: Mapping[str, Any]) -> ScalarControl:
        return replace(
            self,
            minimum=float(mapping.get("minimum", self.minimum)),
            maximum=float(mapping.get("maximum", self.maximum)),
            off_value=mapping.get("off"),
            on_value=mapping.get("on"),
            levels=tuple(mapping.get("levels") or ()),
        )

    @classmethod
    def from_attributes(cls, domain: str, attrs: Mapping[str, Any]) -> ScalarControl:
        options = tuple(str(option) for option in (attrs.get("options") or ()))
        if domain == "select":
            values = tuple(numeric_option(option) for option in options)
            numeric = values and all(value is not None for value in values)
            if not numeric:
                off = next(
                    (o for o in options if o.strip().casefold() in OFF_LABELS), None
                )
                if off is not None:
                    options = (off, *(o for o in options if o != off))
            return cls(
                domain,
                min(values) if numeric else 0.0,
                max(values) if numeric else float(max(1, len(options) - 1)),
                1.0,
                options,
            )
        try:
            low, high, step = (
                float(attrs.get(key, default))
                for key, default in (("min", 0), ("max", 100), ("step", 1))
            )
        except (TypeError, ValueError):
            low, high, step = 0.0, 100.0, 1.0
        if not all(math.isfinite(value) for value in (low, high, step)) or high <= low:
            low, high, step = 0.0, 100.0, 1.0
        return cls(domain, low, high, max(0.0, step))

    def scalar(self, raw: Any) -> float | None:
        if self.domain == "select":
            options = self.levels or self.options
            if raw not in options:
                return None
            values = tuple(numeric_option(option) for option in options)
            if all(value is not None for value in values):
                return numeric_option(raw)
            return float(options.index(raw))
        try:
            value = float(raw)
        except (TypeError, ValueError):
            return None
        return value if math.isfinite(value) else None

    def boolean_values(self) -> tuple[float | str, float | str]:
        if self.domain != "select":
            return (
                self.off_value if self.off_value is not None else self.minimum,
                self.on_value if self.on_value is not None else self.maximum,
            )
        if not self.options:
            raise ValueError("The select entity has no options yet")
        off = next(
            (o for o in self.options if o.strip().casefold() in OFF_LABELS),
            self.options[0],
        )
        on = next(
            (o for o in self.options if o != off and o.strip().casefold() in ON_LABELS),
            next((o for o in self.options if o != off), off),
        )
        return (
            self.off_value if self.off_value is not None else off,
            self.on_value if self.on_value is not None else on,
        )

    def is_on(self, raw: Any) -> bool | None:
        off, _ = self.boolean_values()
        if self.domain == "select":
            return raw != off if raw in self.options else None
        value = self.scalar(raw)
        if self.off_value is not None:
            return value != float(off) if value is not None else None
        return value > self.minimum if value is not None else None

    def percentage(self, raw: Any) -> float | None:
        if self.levels:
            try:
                index = (
                    self.levels.index(raw)
                    if self.domain == "select"
                    else min(
                        range(len(self.levels)),
                        key=lambda i: abs(float(self.levels[i]) - float(raw)),
                    )
                )
            except (TypeError, ValueError):
                return None
            return index * 100 / max(1, len(self.levels) - 1)
        value = self.scalar(raw)
        if value is None or self.maximum <= self.minimum:
            return None
        return max(
            0.0,
            min(100.0, (value - self.minimum) * 100 / (self.maximum - self.minimum)),
        )

    def target(self, value: float, *, percentage: bool = False) -> float | str:
        if percentage and self.levels:
            index = round(max(0.0, min(100.0, value)) * (len(self.levels) - 1) / 100)
            return self.levels[index]
        if percentage:
            value = (
                self.minimum
                + max(0.0, min(100.0, value)) * (self.maximum - self.minimum) / 100
            )
        value = max(self.minimum, min(self.maximum, value))
        if self.domain == "select":
            if not self.options:
                raise ValueError("The select entity has no options yet")
            return min(
                self.levels or self.options,
                key=lambda option: abs(self.scalar(option) - value),
            )
        if self.levels:
            return min(self.levels, key=lambda level: abs(float(level) - value))
        if self.step:
            value = self.minimum + round((value - self.minimum) / self.step) * self.step
        return max(self.minimum, min(self.maximum, value))

    def service(
        self, service: str, data: Mapping[str, Any]
    ) -> tuple[str, dict[str, Any]]:
        """Translate a native accessory command to the scalar domain."""
        off, on = self.boolean_values()
        if service in ("turn_off", "unlock", "close_cover"):
            target = off
        elif service in ("turn_on", "lock", "open_cover", "oscillate"):
            if service == "oscillate":
                target = on if data.get("oscillating") else off
            elif "brightness_pct" in data or "percentage" in data:
                target = self.target(
                    float(data.get("brightness_pct", data.get("percentage"))),
                    percentage=True,
                )
            else:
                target = on
        elif service in (
            "set_cover_position",
            "set_cover_tilt_position",
            "set_percentage",
        ):
            key = {
                "set_cover_position": "position",
                "set_cover_tilt_position": "tilt_position",
                "set_percentage": "percentage",
            }[service]
            target = self.target(float(data[key]), percentage=True)
        elif service == "set_direction":
            target = on if data["direction"] == "reverse" else off
        elif service in ("set_hvac_mode", "set_operation_mode"):
            mode = data.get("hvac_mode", data.get("operation_mode"))
            target = off if mode == "off" else on
        elif service == "select_option":
            option = str(data["option"])
            if self.domain == "select":
                target = option
            else:
                target = self.target(float(option))
        elif service == "set_value" and self.domain != "select":
            # Existing numeric targets already apply their own range and unit
            # conversion. Preserve the precision of temperature writes.
            target = (
                self.target(float(data["value"]))
                if self.levels
                else float(data["value"])
            )
        elif service in ("set_value", "set_temperature"):
            target = self.target(float(data.get("value", data.get("temperature"))))
        else:
            raise ValueError(f"{service} has no scalar mapping")
        if self.domain == "select":
            if target not in self.options:
                raise ValueError(f"{target!r} is not a select option")
            return "select_option", {"entity_id": data["entity_id"], "option": target}
        return "set_value", {"entity_id": data["entity_id"], "value": target}


def validate_mapping(
    control: ScalarControl, mapping: Mapping[str, Any]
) -> dict[str, Any]:
    """Validate against the real source, without executing a service."""
    if control.domain == "sensor":
        return validate_contact_mapping(mapping)
    result = {
        key: value
        for key, value in mapping.items()
        if value is not None and value != ""
    }
    for key in ("off", "on"):
        if key not in result:
            continue
        value = result[key]
        if control.domain == "select":
            if value not in control.options:
                raise ValueError(f"{value!r} is not an option of the source")
        else:
            value = float(value)
            if (
                not math.isfinite(value)
                or not control.minimum <= value <= control.maximum
            ):
                raise ValueError(f"{key} must be within the source range")
            result[key] = value
    if "off" in result and "on" in result and result["off"] == result["on"]:
        raise ValueError("Off and On must be different")
    for key in ("minimum", "maximum"):
        if key in result:
            result[key] = float(result[key])
            if (
                not math.isfinite(result[key])
                or not control.minimum <= result[key] <= control.maximum
            ):
                raise ValueError("Slider bounds must be within the source range")
    low, high = (
        result.get("minimum", control.minimum),
        result.get("maximum", control.maximum),
    )
    if high <= low:
        raise ValueError("Maximum must be above minimum")
    if "levels" in result:
        levels = list(result["levels"])
        if not levels:
            result.pop("levels")
        else:
            if control.domain == "select":
                if any(value not in control.options for value in levels):
                    raise ValueError("Every level must be a source option")
            else:
                levels = [float(value) for value in levels]
                if any(
                    not math.isfinite(value)
                    or not control.minimum <= value <= control.maximum
                    for value in levels
                ):
                    raise ValueError("Every level must be within the source range")
            if len(set(levels)) != len(levels):
                raise ValueError("Levels must be distinct")
            result["levels"] = levels
    if result.get("unit") not in (None, "°C", "°F", "K"):
        raise ValueError("Choose Celsius, Fahrenheit or Kelvin")
    return result


FAN_DOMAIN = "fan"
NUMBER_DOMAIN = "number"
INPUT_NUMBER_DOMAIN = "input_number"
# Both carry min/max/step as attributes and take ``set_value`` with a ``value``
# in their own domain, so anything that only needs a settable number takes
# either. An input_number is how a setpoint gets tested without a device.
NUMBER_DOMAINS = (NUMBER_DOMAIN, INPUT_NUMBER_DOMAIN)
SELECT_DOMAIN = "select"


# --- level <-> percentage, Home Assistant's fan convention ---------------------------------
def level_to_percentage(count: int, index: int) -> int:
    """Level ``index`` (0-based) of ``count`` levels as a percentage, HA style.

    Never 0: with more than 100 levels the lowest would floor to 0, which
    HomeKit reads as off.
    """
    return max(1, ((index + 1) * 100) // count)


# Half a percent of tolerance on the band edge. The Home app does not need it --
# measured 2026-09-13 across four accessories, it sends the exact detent
# (8.333333333333334, 16.666666666666668, 66.66666666666667) and never rounds --
# but a controller that sent 67 for the middle of three would otherwise land a
# level too high, and no exact detent can be mis-assigned by half a percent.
# Sources with more levels than percentages are already on a one-percent slider,
# where the same tolerance would just bias every value upward, so they get none.
def _slop(count: int) -> float:
    return 0.5 if count <= 100 else 0.0


def percentage_to_level(count: int, percentage: float) -> int:
    """Percentage -> level index (0-based), HA style: 1-25 low, 26-50 medium…

    The band edges are exact (100/3 = 33.33…), not the floored percentage
    ``level_to_percentage`` publishes, so rounding at either end stays inside
    the level it came from. They are clamped to 1 the same way, so on a source
    with more levels than percentages 1% still means the lowest speed.
    """
    slop = _slop(count)
    for index in range(count):
        if percentage <= max(1.0, (index + 1) * 100 / count) + slop:
            return index
    return count - 1


def number_levels(info: NumberInfo) -> tuple[float, ...]:
    """The speeds a number entity offers above off.

    A range starting at 0 treats 0 as off; the first level is one step up.
    A range starting above 0 (1..256) has no off value: the lowest is level 1.
    """
    step = info.step if info.step > 0 else 1.0
    low = info.minimum if info.minimum > 0 else step
    if info.maximum < low:
        return (low,)
    count = int(round((info.maximum - low) / step)) + 1
    return tuple(round(low + i * step, 10) for i in range(count))


def oscillate_chosen(domain: str, off: Any, on: Any, raw: Any) -> int | None:
    """Read an Off/On pair the owner chose: only those two values count; any other reads as nothing."""
    if domain in NUMBER_DOMAINS:
        try:
            raw, off, on = float(raw), float(off), float(on)
        except (TypeError, ValueError):
            return None
    return 0 if raw == off else 1 if raw == on else None


# --- Temperature -----------------------------------------------------------------------
def temperature_to_celsius(raw: Any, unit: str | None) -> float | None:
    """A sensor's state and unit -> degrees Celsius for CurrentTemperature, or None.

    Accepts °C, °F and K (Home Assistant's UnitOfTemperature); anything else is
    taken as Celsius already. Non-numeric states (unknown, unavailable) give None.
    """
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None
    if value != value:  # NaN
        return None
    scale = (unit or "").strip().upper().replace("°", "")
    if scale == "F":
        value = (value - 32) * 5 / 9
    elif scale == "K":
        value = value - 273.15
    return round(value, 1)


def celsius_to_unit(value: float, unit: str | None) -> float:
    """Celsius from HomeKit -> the unit the source entity reports in.

    The inverse of ``temperature_to_celsius``; anything that is not °F or K is
    taken to be Celsius already.
    """
    scale = (unit or "").strip().upper().replace("°", "")
    if scale == "F":
        return round(value * 9 / 5 + 32, 1)
    if scale == "K":
        return round(value + 273.15, 1)
    return round(value, 1)


def _trim(value: float | str) -> str:
    """A level as a label: 3.0 -> "3", 2.5 -> "2.5"."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return str(value)
    return str(int(number)) if number == int(number) else str(number)


def speed_to_percentage(source: SpeedSource, raw: Any) -> float | None:
    """HA value of the speed entity -> RotationSpeed percentage, or None to leave it.

    ``raw`` is the fan's ``percentage`` attribute, the number's state, or the
    select's state. Off/unknown/sentinel values return None so the stored
    HomeKit speed survives an off period (HomeKit restores it on turn-on).
    """
    if raw is None:
        return None
    if source.domain == FAN_DOMAIN:
        try:
            pct = float(raw)
        except (TypeError, ValueError):
            return None
        return pct if pct > 0 else None
    if source.domain in NUMBER_DOMAINS:
        try:
            value = float(raw)
        except (TypeError, ValueError):
            return None
        if value <= 0 or not source.levels:
            return None
        index = min(
            range(len(source.levels)),
            key=lambda i: abs(float(source.levels[i]) - value),
        )
    else:
        if str(raw) not in source.levels:
            return None
        index = source.levels.index(str(raw))
    return level_to_percentage(source.count, index)


def speed_levels(
    source: SpeedSource, payload_range: tuple[int, int] | None = None,
) -> tuple[tuple[str, float], ...]:
    """Each speed as the source names it, low -> high, with the Home app percentage it maps to.

    A select's option, a number's value, an MQTT fan's payload (``payload_range``, the
    integration's ``speed_range_min``/``max``), or for any other fan only its percentage
    (the label is then empty). The percentages are the ones this module publishes.
    """
    if source.domain == FAN_DOMAIN:
        count = source.count
        percents = tuple(min(100.0, (index + 1) * source.percentage_step) for index in range(count))
        if payload_range and payload_range[1] - payload_range[0] + 1 == count:
            return tuple((str(payload_range[0] + index), pct) for index, pct in enumerate(percents))
        return tuple(("", pct) for pct in percents)
    return tuple((_trim(level), level_to_percentage(source.count, index)) for index, level in enumerate(source.levels))


def percentage_to_speed(source: SpeedSource, value: float) -> float | str | None:
    """RotationSpeed percentage written by HomeKit -> what to write to the speed entity.

    None means "off" (0 was written); the caller turns the power off instead.
    """
    if value is None or value <= 0:
        return None
    if source.domain == FAN_DOMAIN:
        # Passed through untouched: the controller sends the exact detent
        # (66.66666666666667 for the middle of three, measured 2026-09-13) and
        # the fan entity owns its own level maths -- a three-speed fan takes
        # that value and reports 66 back. Snapping it here would second-guess a fan
        # that already knows its own speeds.
        return float(value)
    if not source.levels:
        return None
    return source.levels[percentage_to_level(source.count, value)]


# Direction Off, the unlit button. Also what an unreadable direction shows: unavailable, unknown,
# no state, or a value outside the pair (owner, 2026-11-10).
DIRECTION_OFF_INDEX = 1


def direction_to_index(source: DirectionSource, raw: Any) -> int | None:
    """HA state/attribute of the direction part -> RotationDirection, or None.

    Mapped by how the Home app draws the Direction button, never by clockwise (owner, 2026-11-10):
    On is the lit button, RotationDirection 0; Off is the unlit one, 1 (Home app
    screenshots of a window fan, 2026-11-03). fan: ``forward`` is On; select: its options are (Off, On);
    switch or helper: on is On. ``reversed`` swaps the two.
    """
    if raw is None:
        return None
    if source.domain == FAN_DOMAIN:
        on = {"forward": True, "reverse": False}.get(str(raw))
    elif source.domain == SELECT_DOMAIN:
        options = source.options or ()
        on = options.index(raw) == 1 if raw in options else None
    else:
        on = {"off": False, "on": True}.get(str(raw))
    if on is None:
        return None
    return 0 if on != source.reversed else 1


def direction_from_index(source: DirectionSource, value: int) -> str | bool:
    """RotationDirection written by HomeKit -> what to write to the direction part.

    0 (lit) is On, 1 (unlit) is Off. fan: ``forward``/``reverse``; select: the On or Off option;
    switch: True for On.
    """
    on = (int(value) == 0) != source.reversed
    if source.domain == FAN_DOMAIN:
        return "forward" if on else "reverse"
    if source.domain == SELECT_DOMAIN:
        options = source.options or ("", "")
        return options[1] if on else options[0]
    return on


def oscillate_to_flag(source: OscillateSource, raw: Any) -> int | None:
    """Read a source without treating missing or invalid values as off."""
    if source.domain == FAN_DOMAIN:
        return int(raw) if isinstance(raw, bool) else None
    if source.domain in NUMBER_DOMAINS:
        try:
            value = float(raw)
        except (TypeError, ValueError):
            return None
        if not float(source.off) <= value <= float(source.on):
            return None
        return int(value > float(source.off))
    if source.domain == SELECT_DOMAIN:
        return int(raw != source.off) if raw in source.options else None
    return {"off": 0, "on": 1}.get(raw) if isinstance(raw, str) else None


def oscillate_from_flag(source: OscillateSource, value: int) -> float | str | bool:
    """Return the source value that enables or disables oscillation."""
    on = value == 1
    if source.domain in (*NUMBER_DOMAINS, SELECT_DOMAIN):
        return source.on if on else source.off
    return on


# --- Write planner ------------------------------------------------------------------------
# One write from a controller as the Home Assistant calls that carry it, ``[(domain, service, data, role)]``.
# Nothing is called here. A scalar source (``number``, ``input_number``, ``select``) keeps the native
# service (``turn_on``, ``oscillate``): the caller's ``_call`` translates it through ``ScalarControl.service``
# with the role's mapping, as it always has. An empty plan means the value is "off" for that part; the caller
# turns the part it depends on off instead.

def _domain(entity_id: str) -> str:
    return entity_id.split(".", 1)[0]


def plan_switch(value: Any, entity_id: str, role: str | None, **_: Any) -> list[tuple]:
    """On or off, in the entity's own domain."""
    return [(_domain(entity_id), "turn_on" if value else "turn_off", {"entity_id": entity_id}, role)]


def plan_level(source_domain: str, entity_id: str, target: Any, role: str | None, *,
               service: str | None = None, attribute: str | None = None) -> tuple:
    """One of a level source's own levels, written as it is (no conversion): a list attribute's value through
    its named ``service`` (a climate's fan modes: ``climate.set_fan_mode`` with ``fan_mode``), a fan's
    percentage, a number's value, else a select's option."""
    data = {"entity_id": entity_id}
    if service:
        domain, name = service.split(".", 1)
        return (domain, name, {**data, attribute: target}, role)
    if source_domain == FAN_DOMAIN:
        return (FAN_DOMAIN, "set_percentage", {**data, "percentage": target}, role)
    if source_domain in NUMBER_DOMAINS:
        return (source_domain, "set_value", {**data, "value": target}, role)
    return (SELECT_DOMAIN, "select_option", {**data, "option": target}, role)


def plan_percent(value: Any, entity_id: str, role: str | None, *, source: Any = None, **_: Any) -> list[tuple]:
    """A percentage: the entity's own brightness (no ``source``), or a speed through its ``SpeedSource``."""
    if value is None or float(value) <= 0:
        return []
    data = {"entity_id": entity_id}
    if source is None:
        return [(_domain(entity_id), "turn_on", {**data, "brightness_pct": float(value)}, role)]
    target = percentage_to_speed(source, value)
    if target is None:
        return []
    return [plan_level(source.domain, entity_id, target, role)]


def plan_choice(value: Any, entity_id: str, role: str | None, *, current: Any = None, **_: Any) -> list[tuple]:
    """One named option. ``None`` (no such option) re-asserts the fan's ``current`` percentage, or 50."""
    data = {"entity_id": entity_id}
    domain = _domain(entity_id)
    if value is None:
        return [(FAN_DOMAIN, "set_percentage", {**data, "percentage": current or 50}, role)]
    if domain == FAN_DOMAIN:
        return [(FAN_DOMAIN, "set_preset_mode", {**data, "preset_mode": value}, role)]
    if domain in ("switch", "input_boolean"):
        return [(domain, "turn_on" if value == "on" else "turn_off", data, role)]
    return [(SELECT_DOMAIN, "select_option", {**data, "option": value}, role)]


def plan_flag(value: Any, entity_id: str, role: str | None, *, source: Any, mapping: Mapping[str, Any] | None = None,
              **_: Any) -> list[tuple]:
    """A 0/1 flag through its ``OscillateSource``; a toggle's picked Off/On pair ("off"/"on", maybe swapped) first."""
    mapping = mapping or {}
    data = {"entity_id": entity_id}
    if source.domain not in SCALAR_DOMAINS and "off" in mapping and "on" in mapping:
        value = int(mapping["on" if value == 1 else "off"] == "on")
    elif mapping:
        return [(source.domain, "oscillate", {**data, "oscillating": value == 1}, role)]
    target = oscillate_from_flag(source, value)
    if source.domain == FAN_DOMAIN:
        return [(FAN_DOMAIN, "oscillate", {**data, "oscillating": target}, role)]
    if source.domain in NUMBER_DOMAINS:
        return [(source.domain, "set_value", {**data, "value": target}, role)]
    if source.domain == SELECT_DOMAIN:
        return [(SELECT_DOMAIN, "select_option", {**data, "option": target}, role)]
    return [(source.domain, "turn_on" if target else "turn_off", data, role)]


PLANNERS = {"on_off": plan_switch, "percent": plan_percent, "choice": plan_choice, "flag": plan_flag}


def plan_write(kind: str, value: Any, entity_id: str, role: str | None = None, **reads: Any) -> list[tuple]:
    """Plan one write of ``kind`` (a key of ``PLANNERS``); ``reads`` are ``source``, ``mapping`` and ``current``."""
    if kind not in PLANNERS:
        raise ValueError(f"no write plan for {kind!r}")
    return PLANNERS[kind](value, entity_id, role, **reads)


# --- Exact temperature, and the pick-map ----------------------------------------------------
# The exact conversion a dial is built on, and the grammar of a stored pick (a mode written as a source's own
# value, a preset, or another select's option) with the match that reads it back. Moved unchanged from the
# thermostat's module (the pick-map's ``key`` was a code, now only a tie-break rank).
MODE_SELECT_DOMAINS = ("select", "input_select")
SWITCH_DOMAINS = ("switch", "input_boolean")  # a power switch as a Thermostat's mode source: its state is the pick
# A power switch's pick may add one other entity in one state: a select's option or a switch's state.
POWER_PAIR_DOMAINS = (*MODE_SELECT_DOMAINS, *SWITCH_DOMAINS)
_ENTITY_ID = re.compile(r"[a-z_]+\.[a-z0-9_]+")


def _scale(unit):
    return (unit or "").strip().upper().replace("°", "")


def to_celsius_exact(value, unit):
    """A temperature in ``unit`` as exact °C (no rounding to a tenth, so a whole °F keeps its grid), or None."""
    if value is None:
        return None
    value = float(value)
    scale = _scale(unit)
    if scale == "F":
        value = (value - 32) / 1.8
    elif scale == "K":
        value -= 273.15
    return round(value, 10)


@dataclass(frozen=True)
class ModeSpec:
    """One mode's stored value, parsed. ``option`` with no ``select`` is the select source's own option; a number source's spec carries
    only ``raw``. ``power`` is a power switch's own state in a compound pick (``on|<entity_id>=<state>``), None for every other form."""

    hvac_mode: str | None
    preset: str | None
    select: str | None
    option: str | None
    raw: str
    power: str | None = None


def _select_part(text, domains=MODE_SELECT_DOMAINS):
    """``<entity_id>=<option>`` with an entity of ``domains`` on the left (a select/input_select unless a power
    switch's pick names more), split at the first ``=``; else None."""
    entity_id, sep, option = text.partition("=")
    if sep and option and _ENTITY_ID.fullmatch(entity_id) and entity_id.split(".", 1)[0] in domains:
        return entity_id, option
    return None


def _power_spec(raw):
    """A power switch's pick: ``on``, ``off``, or ``on|<entity_id>=<state>`` with a select's option or a
    switch's ``on`` / ``off``. Anything else raises: a switch's spec never falls through to ``turn_off``."""
    if raw in ("on", "off"):
        return ModeSpec(None, None, None, raw, raw)
    power, sep, extra = raw.partition("|")
    pair = _select_part(extra, POWER_PAIR_DOMAINS) if power == "on" and sep else None
    if pair is None or pair[0].split(".", 1)[0] in SWITCH_DOMAINS and pair[1] not in ("on", "off"):
        raise ValueError(f"bad mode spec {raw!r}")
    return ModeSpec(None, None, *pair, raw, power=power)


@lru_cache(maxsize=256)  # read on every state change; the specs are a handful of strings
def parse_mode_spec(spec, domain="climate"):
    """A mode spec for a source of ``domain``. A climate: ``<hvac_mode>``, ``<hvac_mode>|preset=<preset>``,
    ``<hvac_mode>|<entity_id>=<option>`` or ``<entity_id>=<option>``. A select: ``<option>`` or
    ``<entity_id>=<option>``. A switch or input_boolean (a power switch): ``on``, ``off`` or
    ``on|<entity_id>=<state>``, the other entity a select or input_select (``=<option>``) or a switch or
    input_boolean (``=on`` / ``=off``). A number is no mode source: only a select pair parses for one. Raises
    ValueError otherwise.

    A select's options are free text, so a ``|`` after the first ``=`` of a select pair belongs to the option
    (``select.x=a|b`` is the option ``a|b``). A climate splits at the first ``|`` only when the whole text is not
    a select pair; a select source's own option is taken verbatim, ``|`` included."""
    raw = str(spec)
    if not raw:
        raise ValueError("empty mode spec")
    if domain in SWITCH_DOMAINS:
        return _power_spec(raw)
    if pair := _select_part(raw):
        return ModeSpec(None, None, *pair, raw)
    if domain == "climate":
        if "|" not in raw:
            return ModeSpec(raw, None, None, None, raw)
        mode, _, extra = raw.partition("|")
        if not mode or "=" in mode:
            raise ValueError(f"bad mode spec {raw!r}")
        key, sep, preset = extra.partition("=")
        if key == "preset" and sep and preset:
            return ModeSpec(mode, preset, None, None, raw)
        if pair := _select_part(extra):
            return ModeSpec(mode, None, *pair, raw)
        raise ValueError(f"bad mode spec {raw!r}")
    if domain in MODE_SELECT_DOMAINS:
        return ModeSpec(None, None, None, raw, raw)
    raise ValueError(f"no mode spec for a {domain} source {raw!r}")  # a number is no mode source


def _spec_parts(spec, domain):
    own = (spec.hvac_mode is not None or spec.power is not None
           or (spec.select is None and domain != "climate"))
    return own + (spec.preset is not None) + (spec.select is not None)


def _spec_matches(spec, domain, source_state, preset, selects):
    if spec.select is not None:
        shown = selects.get(spec.select)
        if getattr(shown, "state", shown) != spec.option:
            return False
    if spec.hvac_mode is not None:
        return source_state == spec.hvac_mode and (spec.preset is None or preset == spec.preset)
    if spec.power is not None:
        # A power switch's compound pick: the switch reads on and the other entity its state.
        return source_state == spec.power
    if spec.select is not None:
        # <entity_id>=<option> alone: on a climate it also means the climate is on.
        return domain != "climate" or source_state not in (None, "off")
    if domain in MODE_SELECT_DOMAINS:
        return source_state == spec.option
    if domain in SWITCH_DOMAINS:
        return source_state == spec.option
    return False


def match_mode(modes, source_state, preset, selects, domain="climate"):
    """The key of the most specific stored pick every part of which matches the device: the source's
    state, its ``preset_mode``, each named select's state (``selects``: entity id → state or state string). Ties go
    to more parts, then the order of ``key``. None when nothing matches. A spec
    that does not parse never matches. ``modes`` is ``[(raw, key), ...]``."""
    best = None
    for raw, key in modes:
        try:
            spec = parse_mode_spec(raw, domain)
        except ValueError:
            continue
        if _spec_matches(spec, domain, source_state, preset, selects or {}):
            rank = (-_spec_parts(spec, domain), key)
            if best is None or rank < best[0]:
                best = (rank, key)
    return None if best is None else best[1]


def pick_for(picks, key):
    """The stored value (``raw``) of the first pick with ``key`` in ``[(raw, key), ...]``, else None: the reverse
    of ``match_mode``."""
    return next((raw for raw, code in picks if code == key), None)


# A number's own range on a HomeKit scale, kelvin and mireds, and HA's colour-temperature split. Pure, shared by
# every type that publishes a number as a scaled characteristic; nothing in this block names a type.

MIRED_MIN = 140  # HAP-python's ColorTemperature bounds, in mireds
MIRED_MAX = 500


def _finite(value: Any) -> float | None:
    """``value`` as a finite float (a number, or a numeric string such as a state), else None."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _decimals(value: float) -> int:
    """How many decimal places ``value`` is written with (0.01 is 2), so a stepped result carries no float tail."""
    return max(0, -int(Decimal(repr(float(value))).as_tuple().exponent))


def clamp_value(value: float, low: float, high: float) -> float:
    """``value`` held between two bounds, given in either order."""
    low, high = (low, high) if low <= high else (high, low)
    return max(low, min(high, value))


def scale_from_range(value: Any, low: Any, high: Any, top: Any) -> float | None:
    """A number's reading in its own range ``low``..``high`` on a scale ``0..top``, clamped to it:
    ``(v - low) * top / (high - low)``. None when the reading is not a finite number, or the range is not readable
    or ``high`` is not above ``low``. A type uses it to show a number as a percentage or a degree."""
    value, low, high, top = _finite(value), _finite(low), _finite(high), _finite(top)
    if None in (value, low, high, top) or high <= low:
        return None
    return clamp_value((value - low) * top / (high - low), 0.0, top)


def scale_to_range(value: Any, low: Any, high: Any, top: Any, step: Any = None) -> float | None:
    """The way back from ``scale_from_range``: a value on the scale ``0..top`` as a number in ``low``..``high``,
    ``low + value * (high - low) / top``, clamped to ``low``..``high`` and put on the number's ``step`` counted
    from ``low`` with no float tail (0.07 stays 0.07). A missing, zero or unreadable step means no stepping. None
    when the value or the range cannot be read, or ``top`` is not above 0."""
    value, low, high, top = _finite(value), _finite(low), _finite(high), _finite(top)
    if None in (value, low, high, top) or high <= low or top <= 0:
        return None
    result = clamp_value(low + value * (high - low) / top, low, high)
    step = _finite(step)
    if step is not None and step > 0:
        digits = max(_decimals(low), _decimals(step))
        result = clamp_value(round(low + round((result - low) / step) * step, digits), low, high)
    return result


def kelvin_to_mired(kelvin: Any) -> int | None:
    """Kelvin to mireds, ``floor(1_000_000 / kelvin)`` exactly as HA's; None for a value that is not above 0."""
    number = _finite(kelvin)
    return None if number is None or number <= 0 else math.floor(1_000_000 / number)


def mired_to_kelvin(mired: Any) -> int | None:
    """Mireds to kelvin, ``floor(1_000_000 / mired)`` exactly as HA's; None for a value that is not above 0."""
    number = _finite(mired)
    return None if number is None or number <= 0 else math.floor(1_000_000 / number)


def mired_range(
    min_kelvin: Any, max_kelvin: Any, outer: tuple[int, int] | None = None
) -> tuple[int, int] | None:
    """The mired range a kelvin source covers, ``(floor(1e6 / max_kelvin), floor(1e6 / min_kelvin))`` in ascending
    order, cut to ``outer`` (``MIRED_MIN``, ``MIRED_MAX``) when given. A source that cannot be read, or whose range
    lies wholly outside ``outer``, gives ``outer`` itself (None when there is none)."""
    first, second = kelvin_to_mired(min_kelvin), kelvin_to_mired(max_kelvin)
    if first is None or second is None:
        return outer
    low, high = sorted((first, second))
    if outer is not None:
        low, high = max(low, min(outer)), min(high, max(outer))
        if low > high:
            return outer
    return low, high


def color_temperature_to_rgbww(
    temperature: int, brightness: int, min_kelvin: int, max_kelvin: int
) -> tuple[int, int, int, int, int]:
    """HA's ``util.color.color_temperature_to_rgbww``, the same arithmetic and rounding: a colour temperature in
    kelvin and a brightness split over the cold and warm channels as ``(0, 0, 0, cold, warm)`` by where the
    temperature sits in the source's mired range. The temperature is held to ``min_kelvin``..``max_kelvin`` first;
    a range of one point is all warm. A zero kelvin raises ZeroDivisionError, as HA's does."""
    max_mireds = math.floor(1_000_000 / min_kelvin)
    min_mireds = math.floor(1_000_000 / max_kelvin)
    mireds = math.floor(1_000_000 / min(max(temperature, min_kelvin), max_kelvin))
    if not (mired_span := max_mireds - min_mireds):
        return (0, 0, 0, 0, brightness)
    cold = ((max_mireds - mireds) / mired_span) * brightness
    warm = brightness - cold
    return (0, 0, 0, round(cold), round(warm))
