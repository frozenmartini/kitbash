"""Pure description of what Kitbash publishes to HomeKit.

No Home Assistant or HAP-python imports: everything here is data and validation,
pinned by its tests with the stdlib alone. The HAP side
(``hap.py``) turns these models into services; the config flow builds them from
user input.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from .controls import SCALAR_DOMAINS

from .control import (
    celsius_to_unit,
    FAN_DOMAIN,
    INPUT_NUMBER_DOMAIN,
    level_to_percentage,
    NUMBER_DOMAIN,
    NUMBER_DOMAINS,
    number_levels,
    oscillate_chosen,
    oscillate_from_flag,
    oscillate_to_flag,
    percentage_to_level,
    percentage_to_speed,
    SELECT_DOMAIN,
    speed_levels,
    speed_to_percentage,
    temperature_to_celsius,
    _trim,
)

from .const import (
    MAX_NAME_LENGTH,
    MAX_NAMED_SPEEDS,
    MAX_PORT,
)

# Old names of the fan mappers, kept so no caller changes (aliases, not copies).
speed_to_homekit = speed_to_percentage
homekit_to_speed = percentage_to_speed
oscillate_to_homekit = oscillate_to_flag
oscillate_from_homekit = oscillate_from_flag

SWITCH_DOMAIN = "switch"
INPUT_BOOLEAN_DOMAIN = "input_boolean"
# Native toggles and scalar controls can all supply an on/off part. The runtime
# adapter translates range endpoints and select options into boolean state.
TOGGLE_DOMAINS = (SWITCH_DOMAIN, INPUT_BOOLEAN_DOMAIN, *SCALAR_DOMAINS)


class ModelError(ValueError):
    """A model cannot be built from the given input.

    ``code`` is the error key the config flow shows (see ``strings.json``).
    """

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


# --- Names ---------------------------------------------------------------------
# HAP names: letters, digits, space and a little punctuation, starting and
# ending on a letter or digit. Anything else is replaced by a space. This mirrors
# the intent of Home Assistant's own ``cleanup_name_for_homekit``.
_NAME_ALLOWED = re.compile(r"[^0-9A-Za-z ,.'\-]")
_NAME_EDGES = "-,. '"
_SPACES = re.compile(r" {2,}")


def cleanup_name(name: str | None, fallback: str = "Kitbash") -> str:
    """Return a name HomeKit accepts, never empty."""
    if not name:
        return fallback
    cleaned = _SPACES.sub(" ", _NAME_ALLOWED.sub(" ", name)).strip()
    cleaned = cleaned.lstrip(_NAME_EDGES)[:MAX_NAME_LENGTH].rstrip(_NAME_EDGES)
    return cleaned or fallback


# --- Ports ---------------------------------------------------------------------
def find_free_port(
    start: int,
    exclude: Iterable[int],
    is_free: Callable[[int], bool],
) -> int:
    """First port >= start that is neither excluded nor refused by ``is_free``.

    ``is_free`` is injected so the search is testable without sockets; the
    integration passes a real bind probe.
    """
    excluded = set(exclude)
    for port in range(start, MAX_PORT + 1):
        if port in excluded:
            continue
        if is_free(port):
            return port
    raise ModelError("no_free_port", "no free TCP port left")


# --- Ceiling fan -------------------------------------------------------------------
# Home Assistant's FanEntityFeature bits (homeassistant/components/fan/__init__.py).
FAN_SET_SPEED = 1
FAN_OSCILLATE = 2
FAN_DIRECTION = 4
FAN_PRESET_MODE = 8

LIGHT_DOMAIN = "light"


@dataclass(frozen=True)
class FanInfo:
    """What the source fan entity can do, as read from its state or registry row."""

    supported_features: int = 0
    preset_modes: tuple[str, ...] = ()
    percentage_step: float = 1.0


@dataclass(frozen=True)
class LightInfo:
    """What the source light entity can do: whether it dims, and its ``supported_color_modes`` and
    its own kelvin range, ``None`` when it gives none. The Fan and the Lock read ``brightness`` only."""

    brightness: bool = False
    modes: tuple[str, ...] = ()
    min_kelvin: float | None = None
    max_kelvin: float | None = None


def _domain_of(entity_id: str) -> str:
    return entity_id.split(".", 1)[0] if "." in entity_id else ""


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    value = str(value).strip()
    return value or None


# --- Assembled fan: power / speed / direction / oscillate from any entities -------------
# The fan kind is built from parts. Each part names an entity and how to read and
# write it; ``fan`` entities carry their own percentage/direction/oscillation,
# ``switch``/``number``/``select`` entities are raw features (as works_with_alexa
# exposes them). Everything here is pure so the mapping is pinned by tests.

OSCILLATE_DOMAINS = (FAN_DOMAIN, *TOGGLE_DOMAINS)
SENSOR_DOMAIN = "sensor"
# Anything that can stand in for a thermometer: a real sensor, or an
# input_number helper standing in for one while a shape is being tested.
# 9.35 wants a reading, not a particular kind of entity. `number` joined the
# other two on 2026-09-14, the same way `barebones.READING_DOMAINS` did and for
# the same reason: a template `number` is how a dummy value is exposed here, and
# the standalone HeaterCooler (removed 2026-11-07) could not be built without a temperature source.
TEMPERATURE_DOMAINS = (SENSOR_DOMAIN, *SCALAR_DOMAINS)


@dataclass(frozen=True)
class NumberInfo:
    """Range of a number entity, and the unit it reports in (if any)."""

    minimum: float = 0.0
    maximum: float = 100.0
    step: float = 1.0
    unit: str | None = None
    levels: tuple[float, ...] = ()


@dataclass(frozen=True)
class SelectInfo:
    """Ordered options of a select entity."""

    options: tuple[str, ...] = ()


@dataclass(frozen=True)
class SpeedSource:
    """Where RotationSpeed comes from.

    RotationSpeed is always published as a percentage: HAP has no other unit
    for it, and the Home app labels the slider "%" whatever range is given.
    A number or select is treated as an ordered list of ``levels`` above off
    and mapped onto 0-100 automatically: number 0..6 step 1 -> levels
    1,2,3,4,5,6 (0 is off) -> 17/33/50/67/83/100; select Low/Medium/High/Turbo
    -> 25/50/75/100; a 0..127 number -> 127 levels on a one-percent grid.
    A fan entity keeps its own percentage and step.
    """

    entity_id: str
    domain: str
    levels: tuple[float | str, ...]  # number values or select options, low -> high
    percentage_step: float = 1.0  # fan entities only

    @property
    def count(self) -> int:
        """How many speeds above off."""
        if self.domain == FAN_DOMAIN:
            return max(1, round(100 / self.percentage_step)) if self.percentage_step else 100
        return len(self.levels)

    @property
    def homekit_props(self) -> dict[str, float]:
        """minValue / maxValue / minStep to publish for RotationSpeed.

        One detent per level, never finer than one percent: a 127-level number
        gets a whole-percent slider rather than a 0.79 grid.
        """
        step = self.percentage_step if self.domain == FAN_DOMAIN else 100 / self.count
        return {"minValue": 0, "maxValue": 100, "minStep": max(1.0, step)}

    @property
    def names(self) -> tuple[str, ...]:
        """A label per level, low -> high, for the optional named-speed switches.

        A select already has the names the user chose (Low, Medium, High); a
        number is labelled by the value it writes; a fan has only percentages,
        so its levels are numbered.
        """
        if self.domain == SELECT_DOMAIN:
            return tuple(str(level) for level in self.levels)
        if self.domain in NUMBER_DOMAINS:
            return tuple(f"Speed {_trim(level)}" for level in self.levels)
        return tuple(f"Speed {index + 1}" for index in range(self.count))


@dataclass(frozen=True)
class DirectionSource:
    """Where RotationDirection comes from, mapped as On and Off (owner, 2026-11-10).

    On is the Home app's lit Direction button (RotationDirection 0), Off the unlit one (1).
    fan: its ``direction`` attribute, forward = On.
    select: its first option = Off, its second = On.
    switch or helper: on = On, off = Off.
    ``reversed`` swaps the two.
    """

    entity_id: str
    domain: str
    reversed: bool = False
    options: tuple[str, str] | None = None  # select only: (Off, On) before reversal


@dataclass(frozen=True)
class OscillateSource:
    """SwingMode binding: toggles, numeric min/max, or select off/on options.

    Other numeric values above the minimum and other select options mean on.
    """

    entity_id: str
    domain: str
    off: float | str = 0.0
    on: float | str = 1.0
    options: tuple[str, ...] = ()


@dataclass(frozen=True)
class ModeSource:
    """Where TargetFanState comes from: a fan's ``preset_mode``, a select or a switch.

    ``auto`` is the preset/option that means Auto; ``manual`` the one that
    means Manual. A fan may leave ``manual`` out (Manual then re-asserts the
    current speed, which drops the preset); a select must name both; a switch
    is fixed at on = Auto, off = Manual (the Vornado's "Auto" switch).
    """

    entity_id: str
    domain: str
    auto: str
    manual: str | None = None


@dataclass(frozen=True)
class AssembledFan:
    """One accessory: a Fanv2 from parts, plus a Lightbulb when a light is given
    and a TemperatureSensor when a temperature sensor is given."""

    name: str
    power_entity_id: str  # fan or switch
    speed: SpeedSource | None
    direction: DirectionSource | None
    oscillate: OscillateSource | None
    mode: ModeSource | None
    light_entity_id: str | None
    brightness: bool
    temperature_entity_id: str | None = None  # sensor entity, any temperature unit
    named_speeds: bool = False  # one Switch service per speed, linked to the Fanv2

    @property
    def power_is_fan(self) -> bool:
        return _domain_of(self.power_entity_id) == FAN_DOMAIN

    @property
    def entity_ids(self) -> tuple[str, ...]:
        """Every source entity, each once, power first."""
        ids = [self.power_entity_id]
        for part in (self.speed, self.direction, self.oscillate, self.mode):
            if part and part.entity_id not in ids:
                ids.append(part.entity_id)
        for entity_id in (self.light_entity_id, self.temperature_entity_id):
            if entity_id and entity_id not in ids:
                ids.append(entity_id)
        return tuple(ids)

    @property
    def speed_names(self) -> tuple[str, ...]:
        """The named-speed labels to publish, low -> high; empty when not asked for."""
        if not self.named_speeds or self.speed is None:
            return ()
        return tuple(
            cleanup_name(name, fallback=f"Speed {index + 1}")[:MAX_NAME_LENGTH]
            for index, name in enumerate(self.speed.names)
        )

    @property
    def light_name(self) -> str:
        return cleanup_name(f"{self.name} Light")[:MAX_NAME_LENGTH]

    @property
    def temperature_name(self) -> str:
        return cleanup_name(f"{self.name} Temperature")[:MAX_NAME_LENGTH]


# --- Building ------------------------------------------------------------------
def _build_speed(
    entity_id: str | None, fan_info: FanInfo,
    number_info: NumberInfo | None, select_info: SelectInfo | None,
) -> SpeedSource | None:
    entity_id = _clean_optional(entity_id)
    if not entity_id:
        return None
    domain = _domain_of(entity_id)
    if domain == FAN_DOMAIN:
        step = float(fan_info.percentage_step or 1.0)
        if not 0 < step <= 100:
            step = 1.0
        return SpeedSource(entity_id, domain, (), percentage_step=step)
    if domain in NUMBER_DOMAINS:
        info = number_info or NumberInfo()
        return SpeedSource(entity_id, domain, info.levels or number_levels(info))
    if domain == SELECT_DOMAIN:
        options = tuple((select_info or SelectInfo()).options)
        if not options:
            raise ModelError("select_without_options", f"{entity_id} lists no options yet")
        return SpeedSource(entity_id, domain, options)
    raise ModelError("bad_speed_source", f"{entity_id} cannot provide a speed")


def _build_direction(
    entity_id: str | None, reversed_: bool, select_info: SelectInfo | None,
) -> DirectionSource | None:
    entity_id = _clean_optional(entity_id)
    if not entity_id:
        return None
    domain = _domain_of(entity_id)
    if domain in (FAN_DOMAIN, *TOGGLE_DOMAINS) and domain != SELECT_DOMAIN:
        return DirectionSource(entity_id, domain, bool(reversed_))
    if domain != SELECT_DOMAIN:
        raise ModelError("bad_direction_source", f"{entity_id} cannot provide a direction")
    options = tuple((select_info or SelectInfo()).options)
    if len(options) < 2:
        raise ModelError("direction_options", f"{entity_id} needs two options for the directions")
    return DirectionSource(entity_id, domain, bool(reversed_), (options[0], options[1]))


def _build_oscillate(
    entity_id: str | None,
    number_info: NumberInfo | None = None,
    select_info: SelectInfo | None = None,
) -> OscillateSource | None:
    entity_id = _clean_optional(entity_id)
    if not entity_id:
        return None
    domain = _domain_of(entity_id)
    if domain not in OSCILLATE_DOMAINS:
        raise ModelError("bad_oscillate_source", f"{entity_id} cannot provide oscillation")
    if domain in NUMBER_DOMAINS:
        info = number_info or NumberInfo()
        if not float("-inf") < info.minimum < info.maximum < float("inf"):
            raise ModelError("bad_oscillate_source", f"{entity_id} needs a finite range")
        return OscillateSource(entity_id, domain, info.minimum, info.maximum)
    if domain == SELECT_DOMAIN:
        options = tuple(dict.fromkeys((select_info or SelectInfo()).options))
        if len(options) < 2:
            raise ModelError("bad_oscillate_source", f"{entity_id} needs off and on options")
        off = next(
            (option for option in options if option.strip().casefold() in
             ("off", "disabled", "disable", "false", "0", "none", "stop", "stopped")),
            options[0],
        )
        on = next(option for option in options if option != off)
        return OscillateSource(entity_id, domain, off, on, options)
    return OscillateSource(entity_id, domain)


def _build_mode(
    entity_id: str | None, auto: str | None, manual: str | None,
    options: tuple[str, ...] | None,
) -> ModeSource | None:
    """The Auto/Manual binding, or None when no Auto option is named."""
    entity_id = _clean_optional(entity_id)
    auto = _clean_optional(auto)
    manual = _clean_optional(manual)
    if entity_id is None:
        if auto or manual:
            raise ModelError("mode_needs_source", "an Auto option needs a mode entity")
        return None
    domain = _domain_of(entity_id)
    if domain in (SWITCH_DOMAIN, INPUT_BOOLEAN_DOMAIN):
        # Auto is On, unless the pair was picked the other way round (owner, 2026-11-04).
        if (auto, manual) == ("off", "on"):
            return ModeSource(entity_id, domain, "off", "on")
        return ModeSource(entity_id, domain, "on", "off")
    if domain not in (FAN_DOMAIN, *SCALAR_DOMAINS):
        raise ModelError("bad_mode_source", f"{entity_id} cannot provide a mode")
    if manual and not auto:
        raise ModelError("manual_needs_auto", "a manual option needs an auto option")
    if not auto:
        return None
    if auto == manual:
        raise ModelError("same_preset", "auto and manual options must differ")
    if domain in SCALAR_DOMAINS and not manual:
        raise ModelError("select_needs_manual", "a select mode needs a manual option too")
    for option in (auto, manual):
        if option and options and domain not in NUMBER_DOMAINS and option not in options:
            raise ModelError("unknown_preset", f"{option!r} is not an option of {entity_id}")
    return ModeSource(entity_id, domain, auto, manual)


def build_assembled_fan(
    name: str | None,
    power_entity_id: str | None,
    *,
    speed_entity_id: str | None = None,
    direction_entity_id: str | None = None,
    direction_reversed: bool = False,
    oscillate_entity_id: str | None = None,
    mode_entity_id: str | None = None,
    auto_option: str | None = None,
    manual_option: str | None = None,
    light_entity_id: str | None = None,
    temperature_entity_id: str | None = None,
    named_speeds: bool = False,
    fan_info: FanInfo | None = None,
    light_info: LightInfo | None = None,
    number_info: NumberInfo | None = None,
    select_info: SelectInfo | None = None,
    direction_select_info: SelectInfo | None = None,
    oscillate_number_info: NumberInfo | None = None,
    oscillate_select_info: SelectInfo | None = None,
    mode_options: tuple[str, ...] | None = None,
    omit: Iterable[str] = (),
) -> AssembledFan:
    """Validate the parts and return the fan to publish.

    With a ``fan`` entity as power and no explicit speed/direction/oscillate/
    mode part, the fan's own features fill those in, so a plain fan entity
    needs nothing else. ``omit`` names parts to leave off even so: "direction",
    "oscillate". ``mode_options`` are the presets or select options of
    the mode entity when it is not the power fan (whose ``fan_info`` is used).
    ``named_speeds`` adds one Switch service per speed level; it needs a speed
    part with few enough levels to be worth naming.
    """
    power_entity_id = _clean_optional(power_entity_id)
    if not power_entity_id or _domain_of(power_entity_id) not in (FAN_DOMAIN, *TOGGLE_DOMAINS):
        raise ModelError("not_a_fan", f"{power_entity_id} is not a fan or switch entity")
    light_entity_id = _clean_optional(light_entity_id)
    if light_entity_id is not None and _domain_of(light_entity_id) not in (LIGHT_DOMAIN, *SCALAR_DOMAINS):
        raise ModelError("not_a_light", f"{light_entity_id} is not a light entity")
    temperature_entity_id = _clean_optional(temperature_entity_id)
    if (
        temperature_entity_id is not None
        and _domain_of(temperature_entity_id) not in TEMPERATURE_DOMAINS
    ):
        raise ModelError(
            "not_a_temperature",
            f"{temperature_entity_id} is not a sensor or input_number entity",
        )

    fan_info = fan_info or FanInfo()
    light_info = light_info or LightInfo()
    power_is_fan = _domain_of(power_entity_id) == FAN_DOMAIN
    features = int(fan_info.supported_features or 0) if power_is_fan else 0

    speed_entity_id = _clean_optional(speed_entity_id)
    if speed_entity_id is None and power_is_fan and features & FAN_SET_SPEED:
        speed_entity_id = power_entity_id
    omit = frozenset(omit)
    direction_entity_id = None if "direction" in omit else _clean_optional(direction_entity_id)
    if direction_entity_id is None and power_is_fan and features & FAN_DIRECTION and "direction" not in omit:
        direction_entity_id = power_entity_id
    oscillate_entity_id = None if "oscillate" in omit else _clean_optional(oscillate_entity_id)
    if oscillate_entity_id is None and power_is_fan and features & FAN_OSCILLATE and "oscillate" not in omit:
        oscillate_entity_id = power_entity_id
    mode_entity_id = _clean_optional(mode_entity_id)
    if mode_entity_id is None and power_is_fan and features & FAN_PRESET_MODE:
        mode_entity_id = power_entity_id
    if mode_entity_id == power_entity_id and power_is_fan:
        mode_options = tuple(fan_info.preset_modes)

    speed = _build_speed(speed_entity_id, fan_info, number_info, select_info)
    named_speeds = bool(named_speeds)
    if named_speeds:
        if speed is None:
            raise ModelError("named_speeds_need_speed", "naming speeds needs a speed part")
        if speed.count > MAX_NAMED_SPEEDS:
            raise ModelError(
                "too_many_speeds",
                f"{speed.count} speeds is too many to name (at most {MAX_NAMED_SPEEDS})",
            )

    return AssembledFan(
        name=cleanup_name(name),
        power_entity_id=power_entity_id,
        speed=speed,
        direction=_build_direction(direction_entity_id, direction_reversed, direction_select_info),
        oscillate=_build_oscillate(
            oscillate_entity_id, oscillate_number_info, oscillate_select_info
        ),
        mode=_build_mode(mode_entity_id, auto_option, manual_option, mode_options),
        light_entity_id=light_entity_id,
        brightness=bool(light_entity_id) and light_info.brightness,
        temperature_entity_id=temperature_entity_id,
        named_speeds=named_speeds,
    )


def on_grid(value: float, low: float, high: float, step: float) -> float:
    """The nearest position of a grid counted from `low`, inside the range. The Home app's grid starts
    at minValue; pyhap snaps a write to multiples of minStep from 0 instead (measured 2026-11-05)."""
    steps = round((float(value) - low) / step)
    return round(min(max(low + steps * step, low), high), 10)
