"""Masking for the Report Log: pure, with no Home Assistant, HAP-python or relative import.

This module masks; it decides nothing about what is recorded. The recorder
chooses the records, and `Masker.record` turns one record into the form that
may leave the house.

The owner's rule (c): the first character of a value is kept and every other
character becomes one `*`, so `Example Fan` is `E**********`. Every `_` and `.`
is kept, and so are the last two characters where they are digits (owner,
2026-11-12): `Example Fan 123` is `E************23`. An entity id keeps its domain
and masks the object id: `fan.example_fan_2` is `fan.e******_***_2`. The
controller address is always `xxx.xxx.xxx.xxx`, so no part of it shows.

What is masked, and what is not:

* entity ids (a known one, or any `<domain>.<object_id>` whose domain is an
  entity domain) in a value, in free text and as a dictionary key;
* the names the caller knows (`names`: entry titles, part names, the Home
  Assistant names of sources and devices, the `Name` and `ConfiguredName` values
  the accessories carry), as whole words anywhere in a string, longest first;
* the value of a name field (`NAME_KEYS`), even when it is not yet in `names`;
* the values of the `Name` and `ConfiguredName` characteristics;
* the controller address (`from`), by the same rule.

The exempt rule: a name is matched only as a whole word, so `Fan` is never
found inside `Fanv2.Active`, and a word in `exempt` (HAP service and
characteristic names, the type labels, kitbash's own words) is never masked.
Numbers, booleans, `None` and the values of `KEEP_KEYS` are kept as they are.
A free-text service name such as `light.turn_on` is masked when `light` is a
domain: structured `call` records keep `domain` and `service` in `KEEP_KEYS`.

`never` is a second line behind the recorder. The recorder already drops, at any
depth and for both outputs, the keys in `trace.NEVER_KEYS` (the PIN, setup code,
setup id, setup URI and pairing-QR secret); `report.py` passes that same set
here, so the report drops them again if one ever reaches the masker. It is
defined once, in `trace.py`, never here.

A `Masker` is immutable once built: nothing assigns to it after `__init__`, so
the writer thread may read one while the event loop builds the next.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

MASK = "*"

# Characteristics whose value is a name the Home app may have set.
NAME_CHARS = frozenset({"Name", "ConfiguredName"})
# Record fields that always hold a name.
NAME_KEYS = frozenset({"acc", "title", "name", "friendly_name"})
# Record fields that hold the controller's address.
ADDRESS_KEYS = frozenset({"from"})
# What every controller address becomes (owner, 2026-11-12).
ADDRESS_MASK = "xxx.xxx.xxx.xxx"
# Record fields whose value is kitbash's own word or a number: kept as is.
KEEP_KEYS = frozenset({
    "t", "kind", "event", "char", "service", "domain", "change", "type", "episode", "level",
    "logger", "kitbash", "ha", "install", "severity", "translation_key", "issue_id",
})

# The last two characters of a value where they are digits (`Fan 2`, `fan_12`, `Fan 123` -> `23`): kept by `mask`.
_LAST_DIGITS = re.compile(r"\d{1,2}$")
# Characters `mask` always keeps.
_KEPT_CHARS = frozenset("_.")
# Structural keys of a record: never renamed, even if a name happens to equal one.
_STRUCTURAL_KEYS = KEEP_KEYS | NAME_KEYS | ADDRESS_KEYS | frozenset({
    "value", "old", "new", "raw", "stored", "chars", "note",
})
# The fields of a record carrying a `char` that hold the characteristic's value.
_VALUE_KEYS = ("value", "old", "new")
# `hk_write` fields holding values keyed by characteristic name.
_CHAR_MAP_KEYS = frozenset({"raw", "stored"})


def mask(value: str) -> str:
    """Rule (c): the first character, every `_` and `.`, and the last two characters where they are digits kept; every
    other character one `*`: `Example Fan` -> `E**********`, `example_fan_2` -> `e******_***_2`, `Fan 123` -> `F*****23`."""
    keep = {0}
    keep.update(index for index, char in enumerate(value) if char in _KEPT_CHARS)
    if found := _LAST_DIGITS.search(value):
        keep.update(range(found.start(), found.end()))
    return "".join(char if index in keep else MASK for index, char in enumerate(value))


def mask_entity_id(value: str) -> str:
    """`domain.object` -> `domain.` + the object id masked: `fan.example_fan_2` -> `fan.e******_***_2`."""
    domain, dot, object_id = value.partition(".")
    if not dot:
        return mask(value)
    return f"{domain}.{mask(object_id)}"


def _last_part(char: Any) -> str:
    return char.rsplit(".", 1)[-1] if isinstance(char, str) else ""


def _mask_address(value: Any) -> Any:
    """The controller address (owner 2026-11-12): always ``xxx.xxx.xxx.xxx``, so no part of it shows."""
    return None if value is None else ADDRESS_MASK


def _mask_whole(value: Any) -> Any:
    """A value masked whole whatever its type; `None` stays `None`."""
    if value is None:
        return None
    return mask(value if isinstance(value, str) else str(value))


class Masker:
    """Masks one record for the Report Log. See the module docstring for the rules."""

    def __init__(self, names: Iterable[str] = (), entity_ids: Iterable[str] = (),
                 domains: Iterable[str] = frozenset(), exempt: Iterable[str] = frozenset(),
                 never: Iterable[str] = frozenset(), shown: Iterable[str] = frozenset()) -> None:
        # ``shown``: names written in the clear (the title of the device whose switch started the report; owner,
        # 2026-11-12), as whole words and as a whole name field. Like ``exempt``, never masked.
        self._shown = frozenset(n for n in shown if isinstance(n, str) and n)
        self._exempt = frozenset(exempt) | self._shown
        self._never = frozenset(str(key).lower() for key in never)
        self._domains = frozenset(domains)
        self._entity_ids = frozenset(i for i in entity_ids if isinstance(i, str) and i)
        self._names = frozenset(
            n for n in names if isinstance(n, str) and n and n not in self._exempt)
        ids = sorted(self._entity_ids, key=lambda i: (-len(i), i))
        parts = [re.escape(i) for i in ids]
        if self._domains:
            doms = sorted(self._domains, key=lambda d: (-len(d), d))
            parts.append(r"(?:" + "|".join(map(re.escape, doms)) + r")\.[a-z0-9_]+")
        self._id_re = (
            re.compile(r"(?<![\w.])(?:" + "|".join(parts) + r")(?!\w)") if parts else None)
        # Shown names join the pattern, longest first, and are written back as they are: a shorter known name inside
        # one (``Garden`` in a shown ``Garden test``) is then never masked there.
        ordered = sorted(self._names | self._shown, key=lambda n: (-len(n), n))
        self._name_re = (
            re.compile(r"(?<![A-Za-z0-9_])(?:" + "|".join(map(re.escape, ordered))
                       + r")(?![A-Za-z0-9_])") if ordered else None)

    def text(self, value: str) -> str:
        """A string with every entity id, then every known name, masked."""
        if self._id_re is not None:
            value = self._id_re.sub(lambda m: mask_entity_id(m.group(0)), value)
        if self._name_re is not None:
            value = self._name_re.sub(
                lambda m: m.group(0) if m.group(0) in self._shown else mask(m.group(0)), value)
        return value

    def record(self, value: Any) -> Any:
        """A masked deep copy of `value`; the input is never changed."""
        return self._walk(value)

    def _name_field(self, value: Any) -> Any:
        """A field that always holds a name: masked whole when `text` finds nothing in it."""
        if isinstance(value, str):
            if value in self._exempt:
                return value
            masked = self.text(value)
            if masked == value and value and not self._only_shown(value):
                return mask(value)
            return masked
        if isinstance(value, (list, tuple)):
            # A ``changed`` entity record's ``friendly_name: [old, new]``: each is a name, learnt or not.
            return [self._name_field(item) for item in value]
        return self._walk(value)

    def _only_shown(self, value: str) -> bool:
        """Whether ``value`` is nothing but shown names and separators (``Kitchen Fan / Kitchen Fan``)."""
        if not self._shown:
            return False
        rest = value
        for name in sorted(self._shown, key=len, reverse=True):
            rest = re.sub(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])", "", rest)
        return not any(char.isalnum() for char in rest)

    def _whole(self, value: Any) -> Any:
        """A value masked whole, unless it is a shown name."""
        return value if isinstance(value, str) and value in self._shown else _mask_whole(value)

    def _key(self, key: Any) -> Any:
        if isinstance(key, str) and key not in _STRUCTURAL_KEYS:
            return self.text(key)
        return key

    def _kept(self, value: Any) -> Any:
        """A kept value: copied, with the `never` keys still dropped, nothing masked."""
        if isinstance(value, Mapping):
            return {k: self._kept(v) for k, v in value.items()
                    if not (isinstance(k, str) and k.lower() in self._never)}
        if isinstance(value, (list, tuple)):
            return [self._kept(v) for v in value]
        return value

    def _walk(self, value: Any, char_map: bool = False) -> Any:
        if isinstance(value, str):
            return self.text(value)
        if isinstance(value, Mapping):
            return self._walk_dict(value, char_map)
        if isinstance(value, (list, tuple)):
            return [self._walk(item) for item in value]
        return value

    def _walk_dict(self, value: Mapping, char_map: bool) -> dict:
        named_char = _last_part(value.get("char")) in NAME_CHARS
        out: dict[Any, Any] = {}
        for key, item in value.items():
            if isinstance(key, str) and key.lower() in self._never:
                continue
            new_key = self._key(key)
            if key in KEEP_KEYS:
                out[new_key] = self._kept(item)
            elif key in NAME_KEYS:
                out[new_key] = self._name_field(item)
            elif key in ADDRESS_KEYS:
                out[new_key] = (self._walk(item) if isinstance(item, (Mapping, list, tuple))
                                else _mask_address(item))
            elif named_char and key in _VALUE_KEYS:
                out[new_key] = (self._walk(item) if isinstance(item, (Mapping, list, tuple))
                                else self._whole(item))
            elif char_map and _last_part(key) in NAME_CHARS:
                out[new_key] = (self._walk(item) if isinstance(item, (Mapping, list, tuple))
                                else self._whole(item))
            elif key in _CHAR_MAP_KEYS and isinstance(item, Mapping):
                out[new_key] = self._walk(item, char_map=True)
            else:
                out[new_key] = self._walk(item)
        return out
