"""Preset switches (Plan D, owner 2026-12-09): a Switch over one option of a
dropdown (a ``select`` or an ``input_select``), one preset of a climate or one preset of a fan, added only through the
device menu's "＋ Add switch from device" row (D1, D11; the fan, R4).

- **On** is the source's value equal to the option: a dropdown's state, a climate's or a fan's ``preset_mode``. Any
  other value, ``None`` and a climate's ``none`` included, reads Off (second read 5); ``unknown`` keeps the last value
  and ``unavailable`` is No Response (the recovery part's rule, R4). **While the fan or the climate is off, every
  preset switch of it reads Off** (R4, R9, R16): display only, nothing is sent and the device keeps its preset.
- **A tap On** selects the option: ``select_option`` / ``climate.set_preset_mode`` / ``fan.set_preset_mode``; a fan
  that is off gets one ``fan.turn_on`` with the preset instead (R10, R17). A climate that is off gets the preset only,
  no mode guessed (R16).
- **A tap Off** of the switch shown On sends its Off (D9, D17, D18, R15): a dropdown of two options, the other one;
  otherwise the option picked in "When a switch turns off, change to"; a climate's "Back to regular mode (if no preset
  is required)" sends ``climate.set_hvac_mode`` with the mode the climate reports at the tap, only while that mode is
  one of its ``hvac_modes`` (third read 3); a fan's "Back to regular speed (if no preset is required)" sends
  ``fan.turn_on`` with ``percentage``: the last speed the fan reported with no preset (``LastSpeed``, kept in memory
  only), else the lowest speed, one ``percentage_step``. An Off that would change nothing (the switch is shown Off; its
  Off is its own option; the climate's mode is not one it lists) sends nothing and shows the read value again (second
  read 6, 7; B4); a tap Off while the source reads ``unknown`` sends nothing and shows On again (third read 3).
  After "Back to regular …" the switch is held until the source next reports, as every write is; a device that keeps
  its preset shows On again then (third read 4, accepted).
- **"Back to regular …" is offered** (R18): a fan's when it supports a speed (``FanEntityFeature.SET_SPEED``); a
  climate's never when ``none`` is in its list (``none`` is the Off choice there), else when it reads no preset now or
  the recorder's kept history of it holds such a reading (``regular``; the history is read by the flow).
- A climate's ``none`` (HA's ``PRESET_NONE``) is never a switch, but can be the Off pick (D14, D17); a dropdown's option
  named ``none`` is a switch like any other (third read 15).

Stored per part (``CONF_OPTION``, ``CONF_OFF``): ``{"preset": "<option>"}``, ``{"mode": true}`` (a climate) or
``{"speed": true}`` (a fan) (third read 2; R15).

Pure: Home Assistant is imported only inside ``label``.
"""

from __future__ import annotations

from typing import Any

from ...const import CONF_POWER
from ...homekit.declaration import Written
from ...homekit.units import Unit
from ...recovery import readable

CLIMATE = "climate"
FAN = "fan"
DROPDOWNS = ("select", "input_select")
# HA's PRESET_NONE: "no preset" on a climate.
NONE = "none"
# ``ClimateEntityFeature.PRESET_MODE``.
PRESET_FEATURE = 16
# ``FanEntityFeature.SET_SPEED`` and ``FanEntityFeature.PRESET_MODE``.
FAN_SPEED_FEATURE = 1
FAN_PRESET_FEATURE = 8
# The pick's values for "Back to regular …" (form only; stored as ``{"mode": true}`` and ``{"speed": true}``).
MODE = "kitbash:regular_mode"
SPEED = "kitbash:regular_speed"
# The owner's labels (D18, 10:30 AM PST; R15).
MODE_LABEL = "Back to regular mode (if no preset is required)"
SPEED_LABEL = "Back to regular speed (if no preset is required)"


def is_preset(acc: Any) -> bool:
    """A draft accessory (or page-2 item) that is a preset switch: it carries an option."""
    return isinstance(acc, dict) and acc.get("option") is not None


def key(entity: str, option: str | None = None) -> str:
    """A page-2 item's key: the entity for a plain switch, ``entity|option`` for a preset (second read 1)."""
    return entity if option is None else f"{entity}|{option}"


def item_key(item: dict[str, Any]) -> str:
    return key(item["entity"], item.get("option"))


def domain(entity: str) -> str:
    return entity.split(".", 1)[0]


def has_presets(entity: str) -> bool:
    """A climate or a fan: its presets are its ``preset_modes``."""
    return domain(entity) in (CLIMATE, FAN)


def choices(entity: str, attrs: dict[str, Any]) -> list[str]:
    """The source's whole list, as it reports it: a dropdown's ``options``, a climate's or a fan's ``preset_modes``
    (a climate's ``none`` included); ``[]`` when it reports none."""
    listed = attrs.get("preset_modes" if has_presets(entity) else "options")
    return [str(option) for option in listed] if isinstance(listed, (list, tuple)) else []


def switchable(entity: str, attrs: dict[str, Any]) -> list[str]:
    """The options that are switches: a dropdown of two or more, every option; a climate with the preset feature, its
    presets but ``none`` (third read 14: one is enough); a fan with the preset feature, every preset (G5)."""
    listed = choices(entity, attrs)
    features = int(attrs.get("supported_features") or 0)
    if domain(entity) == CLIMATE:
        return [option for option in listed if option != NONE] if features & PRESET_FEATURE else []
    if domain(entity) == FAN:
        return listed if features & FAN_PRESET_FEATURE else []
    return listed if len(listed) >= 2 else []


def has_pick(entity: str, listed: list[str]) -> bool:
    """Whether the source draws "When a switch turns off, change to": every climate (D18, third read 1) and every fan
    (B3); a dropdown of three or more (D9), or one whose list is not read (two is the only count whose Off is
    automatic)."""
    return has_presets(entity) or len(listed) != 2


def automatic_off(entity: str, listed: list[str], option: str) -> dict[str, str] | None:
    """A dropdown of two: Off is the other option (D9); else None (picked)."""
    if has_presets(entity) or len(listed) != 2 or option not in listed:
        return None
    return {"preset": next(other for other in listed if other != option)}


def no_preset(value: Any) -> bool:
    """A reading of no preset: ``none``, ``None`` or empty (R18)."""
    return value is None or value in (NONE, "")


def reads_no_preset(attrs: dict[str, Any]) -> bool:
    """The source reads no preset now (R18): it reports ``preset_mode``, and that is no preset. One that reports no
    ``preset_mode`` at all (an ``unavailable`` climate carries only its capability attributes) gives no reading."""
    return "preset_mode" in attrs and no_preset(attrs["preset_mode"])


def regular(entity: str, attrs: dict[str, Any], recorded: Any = None) -> bool:
    """Whether the pick offers "Back to regular …" (R18): a fan's when it supports a speed; a climate's never when
    ``none`` is in its list, else when it reads no preset now (``reads_no_preset``) or ``recorded`` (the
    ``preset_mode`` values the recorder kept of it, ``None`` when not read) holds such a reading; a dropdown's never."""
    if domain(entity) == FAN:
        return bool(int(attrs.get("supported_features") or 0) & FAN_SPEED_FEATURE)
    if domain(entity) != CLIMATE or NONE in choices(entity, attrs):
        return False
    return reads_no_preset(attrs) or any(no_preset(value) for value in recorded or ())


def pick_values(entity: str, listed: list[str], regular_too: bool = False) -> list[str]:
    """The pick's values: every option of the list, a switched-on one too (second read 7), a climate's ``none``
    included; then, when ``regular_too`` (``regular``), a climate's "Back to regular mode" (D18) or a fan's "Back to
    regular speed" (R15)."""
    extra = {CLIMATE: MODE, FAN: SPEED}.get(domain(entity)) if regular_too else None
    return [*listed, extra] if extra else list(listed)


def pick_label(value: str) -> str | None:
    """The owner's label of a "Back to regular …" value; None for an option."""
    return {MODE: MODE_LABEL, SPEED: SPEED_LABEL}.get(value)


def stored(value: str) -> dict[str, Any]:
    """A pick as stored."""
    if value == MODE:
        return {"mode": True}
    if value == SPEED:
        return {"speed": True}
    return {"preset": value}


def picked(off: Any) -> str | None:
    """A stored Off as the pick's value."""
    if not isinstance(off, dict):
        return None
    if off.get("mode") is True:
        return MODE
    if off.get("speed") is True:
        return SPEED
    return off.get("preset") if isinstance(off.get("preset"), str) else None


def offered(entity: str, attrs: dict[str, Any], option: str, off: Any) -> bool:
    """Whether a saved preset switch is still offered (D12, third read 13): its option, and its Off preset, are in the
    list the source reports now. A source that reports no list (not loaded yet) is taken as offering them."""
    listed = choices(entity, attrs)
    if not listed:
        return True
    if option not in listed or (domain(entity) == CLIMATE and option == NONE):
        return False
    return off is None or off.get("mode") is True or off.get("speed") is True or off.get("preset") in listed


def label(ctx: Any, entity: str, option: str) -> str:
    """The option as Home Assistant's UI shows it (its translation: the entity's own, then a climate's preset in the
    climate integration's; a fan's presets have no component translation, G5), else the option itself (second read
    16)."""
    try:
        from homeassistant.helpers import entity_registry as er
        from homeassistant.helpers.translation import async_get_cached_translations
    except ImportError:
        return option
    hass = ctx.hass
    entry = er.async_get(hass).async_get(entity)
    language = getattr(hass.config, "language", None) or "en"
    keys = []
    platform, translation = getattr(entry, "platform", None), getattr(entry, "translation_key", None)
    climate = domain(entity) == CLIMATE
    if platform and translation:
        tail = f"state_attributes.preset_mode.state.{option}" if has_presets(entity) else f"state.{option}"
        keys.append((platform, "entity", f"component.{platform}.entity.{domain(entity)}.{translation}.{tail}"))
    if climate:
        keys.append((CLIMATE, "entity_component",
                     f"component.climate.entity_component._.state_attributes.preset_mode.state.{option}"))
    for integration, category, name in keys:
        try:
            text = async_get_cached_translations(hass, language, category, integration).get(name)
        except (AttributeError, KeyError, TypeError):
            text = None
        if text:
            return str(text)
    return option


# --- HomeKit: the Switch's (and the Outlet's) ``On`` row ---


def current(state: Any) -> Any:
    """The source's value: a climate's or a fan's ``preset_mode``, a dropdown's state."""
    return state.attributes.get("preset_mode") if has_presets(state.entity_id) else state.state


def device_off(state: Any) -> bool:
    """A fan or a climate that is off (R4, R16): its preset switches all show Off."""
    return has_presets(state.entity_id) and state.state == "off"


def shown_on(state: Any, option: str) -> bool:
    """The one rule of the read and the write (B4): On when the source reports this option and is not off."""
    return not device_off(state) and current(state) == option


def read(model: Any, row: Any, state: Any, scalar: Any, mapping: Any, states: Any) -> bool:
    """On: the source's value is the option, and a fan or a climate is not off."""
    return shown_on(state, model.option)


def write(model: Any, value: Any, *, row: Any, shown: Any, properties: Any, states: Any, read: Any, mapping: Any,
          owner: Any) -> Written:
    """A tap On selects the option; a tap Off of the switch shown On sends its Off. An Off that would change nothing
    sends nothing and pushes the read value back (``check=False``: the phone redraws the switch it moved). ``owner``
    is the row's ``LastSpeed`` unit (a fan's last speed with no preset)."""
    entity = model.entity_id
    state = states(entity)
    if value:
        if domain(entity) == FAN and readable(state) and state.state == "off":
            return Written(calls=((FAN, "turn_on", {"entity_id": entity, "preset_mode": model.option}, CONF_POWER),))
        if domain(entity) == CLIMATE and readable(state) and device_off(state) and current(state) == model.option:
            # R16: a climate that is off already holding this preset reports nothing new, so no report would turn the
            # switch back: the preset is sent, and Off shown at once (a climate the preset turns on then reports On).
            return Written(calls=(_select(entity, model.option),), pushes=((row.char, False, entity, False),))
        return Written(calls=(_select(entity, model.option),))
    if not readable(state):
        # Nothing can be sent (third read 3). ``unknown`` keeps the last value, and Home writes Off only to a switch
        # it showed On: show On again. ``unavailable`` or missing is No Response already.
        if state is not None and state.state == "unknown":
            return Written(pushes=((row.char, True, entity, False),))
        return Written()
    on = shown_on(state, model.option)
    back = Written(pushes=((row.char, on, entity, False),))
    if not on:
        return back
    if model.off_mode:
        mode = state.state
        if domain(entity) != CLIMATE or mode not in (state.attributes.get("hvac_modes") or ()):
            return back
        return Written(calls=((CLIMATE, "set_hvac_mode", {"entity_id": entity, "hvac_mode": mode}, CONF_POWER),))
    if model.off_speed:
        if domain(entity) != FAN:
            return back
        speed = getattr(owner, "speed", None)
        if speed is None:
            speed = lowest_speed(state.attributes)
        if speed is None:
            return back
        return Written(calls=((FAN, "turn_on", {"entity_id": entity, "percentage": speed}, CONF_POWER),))
    if not model.off_option or model.off_option == model.option:
        return back
    return Written(calls=(_select(entity, model.off_option),))


def lowest_speed(attrs: dict[str, Any]) -> int | None:
    """A fan's lowest speed as a percentage (R15): one ``percentage_step``, rounded down so it never reaches the
    second speed, at least 1; None when the fan reports no step."""
    try:
        step = float(attrs.get("percentage_step"))
    except (TypeError, ValueError):
        return None
    return max(1, int(step)) if step > 0 else None


def speed_seen(state: Any) -> int | None:
    """A fan's speed it reports with no preset while on (R15), as a percentage; else None."""
    if state is None or domain(state.entity_id) != FAN or state.state != "on":
        return None
    if not no_preset(state.attributes.get("preset_mode")):
        return None
    percentage = state.attributes.get("percentage")
    if isinstance(percentage, bool) or not isinstance(percentage, (int, float)) or not 0 < percentage <= 100:
        return None
    return int(percentage)


class LastSpeed(Unit):
    """A fan's last speed with no preset (R15), for "Back to regular speed": read from each state of its source the
    accessory applies, and at build; kept in memory only, so a restart forgets it (the lowest speed then)."""

    speed: int | None = None

    @classmethod
    def build(cls, host: Any, role: str | None, source: Any, units: list, driver: Any) -> LastSpeed:
        unit = super().build(host, role, source, units, driver)
        unit.after_apply(host.model.entity_id)
        return unit

    def after_apply(self, entity_id: str) -> None:
        if entity_id != self.host.model.entity_id:
            return
        seen = speed_seen(self.host.hass.states.get(entity_id))
        if seen is not None:
            self.speed = seen


def _select(entity: str, option: str) -> tuple:
    """The call selecting ``option`` on the source."""
    if domain(entity) == CLIMATE:
        return (CLIMATE, "set_preset_mode", {"entity_id": entity, "preset_mode": option}, CONF_POWER)
    if domain(entity) == FAN:
        return (FAN, "set_preset_mode", {"entity_id": entity, "preset_mode": option}, CONF_POWER)
    return (domain(entity), "select_option", {"entity_id": entity, "option": option}, CONF_POWER)
