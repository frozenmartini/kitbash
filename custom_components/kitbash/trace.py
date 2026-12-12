"""The recorder: one process-wide stream of structured records, two outputs.

Every record is one JSON object: ``t`` (UTC, milliseconds, ``Z``), ``acc`` (the
accessory label: the entry title, or ``<device> / <part>``), ``kind``, then the
kind's own fields. The shared HAP path writes structured kinds (``hk_fetch``,
``hk_read``, ``hk_put``, ``hk_write``, ``entity``, ``push``, ``call``,
``call_done``, ``call_failed``); a text call ``trace("fmt %s", x)`` still works
and becomes ``{"kind": "note", "text": ...}``.

Two outputs, each off by default:

* the **dev trace** (``kitbash: dev_mode: true``): unmasked, one
  ``kitbash-<UTC %Y%m%d-%H%M%S>.jsonl`` per Core start, in the directory the
  live copy's ``.dev-install`` names on its ``logs_dir:`` line, else
  ``<config>/kitbash/logs/``;
* the **report sink** (the Report Log switch): a callable that receives each
  record; ``report.py`` masks and writes it.

With neither on, :attr:`Recorder.enabled` is false and a record costs one
attribute read. Fields are copied to plain JSON values on the calling thread
(the writer never reads a live state or a characteristic); one daemon thread
does every disk write and sink call, so nothing here touches the disk on the
event loop. Pure: no Home Assistant, HAP-python or voluptuous import at run time.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime, timezone
import json
import logging
import os
import queue
import threading
from typing import Any

from .const import DOMAIN

# Never recorded, in either output, at any depth (compared lower-case). The one
# definition: the report's masker receives it from here.
NEVER_KEYS = frozenset({"pincode", "pin", "setup_code", "setup_id", "xhm_uri", "setup_uri", "qr", "qr_secret"})

DEV_FILENAME_FORMAT = "kitbash-%Y%m%d-%H%M%S.jsonl"
MARKER_LOGS_DIR = "logs_dir:"
_MAX_DEPTH = 32

_LOGGER = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def plain(value: Any, _depth: int = 0) -> Any:
    """A copy of ``value`` made of JSON values only.

    Dicts (any mapping), lists, tuples, sets and frozensets are copied
    recursively (a set sorted by ``repr``); str, int, float, bool and ``None``
    are kept; anything else becomes its ``repr``. A dict key in
    :data:`NEVER_KEYS` (lower-case) is dropped at any depth.
    """
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if _depth >= _MAX_DEPTH:
        return repr(value)
    if isinstance(value, Mapping):
        out = {}
        for key, item in value.items():
            if isinstance(key, str) and key.lower() in NEVER_KEYS:
                continue
            if not (key is None or isinstance(key, (str, int, float, bool))):
                key = repr(key)
            out[key] = plain(item, _depth + 1)
        return out
    if isinstance(value, (list, tuple)):
        return [plain(item, _depth + 1) for item in value]
    if isinstance(value, (set, frozenset)):
        return [plain(item, _depth + 1) for item in sorted(value, key=repr)]
    return repr(value)


class _Marker:
    """A queue item that is not a record: ``flush`` sets its event; ``stop`` also ends the writer."""

    __slots__ = ("event", "stop")

    def __init__(self, stop: bool = False) -> None:
        self.event = threading.Event()
        self.stop = stop


class Recorder:
    """The process-wide recorder. ``RECORDER`` is the one Home Assistant uses; tests make their own."""

    def __init__(self) -> None:
        # Re-entrant: a logging handler that turns a warning into a report
        # record may run on a thread that already holds the lock.
        self._lock = threading.RLock()
        self._queue: queue.SimpleQueue = queue.SimpleQueue()
        self._thread: threading.Thread | None = None
        self._dev = None  # the open dev file, or None
        self._dev_path: str | None = None
        self._sink: Callable[[dict], None] | None = None
        self._warned = False

    # -- state --
    @property
    def enabled(self) -> bool:
        """A dev file is open or a report sink is set. Read without the lock."""
        return self._dev is not None or self._sink is not None

    @property
    def dev_path(self) -> str | None:
        return self._dev_path

    def on_writer_thread(self) -> bool:
        """Whether the caller is the writer thread, i.e. is writing an output right now."""
        return threading.current_thread() is self._thread

    # -- input --
    def record(self, acc: str, kind: str, fields: Mapping[str, Any]) -> None:
        """Queue one record to every output that is on now; nothing at all when none is."""
        if self._dev is None and self._sink is None:
            return
        try:
            record = {"t": _now(), "acc": acc, "kind": kind, **plain(fields)}
        except Exception:  # noqa: BLE001 - a record never breaks the caller
            self._warn("could not copy a %s record", kind)
            return
        with self._lock:
            dev, sink = self._dev, self._sink
            if dev is None and sink is None:
                return
            self._queue.put((record, dev, sink))

    def report_only(self, record: Mapping[str, Any]) -> None:
        """Queue ``record`` to the report sink only (header, ``report_stopped``, ``log``); nothing when no sink."""
        if self._sink is None:
            return
        try:
            copied = plain(record)
        except Exception:  # noqa: BLE001
            self._warn("could not copy a report record")
            return
        with self._lock:
            if self._sink is not None:
                self._queue.put((copied, None, self._sink))

    def set_report_sink(self, sink: Callable[[dict], None] | None, first: Mapping[str, Any] | None = None,
                        last: Mapping[str, Any] | None = None) -> None:
        """Set (or, with ``None``, remove) the report sink.

        ``first`` is queued to the new sink before the lock is released, so no
        record from another thread can land ahead of it; ``last`` is queued to the
        old sink in the same step, so none can land after it. Records already
        queued for an old sink are still delivered to it.
        """
        copied = plain(first) if first is not None else None
        copied_last = plain(last) if last is not None else None
        with self._lock:
            if copied_last is not None and self._sink is not None:
                self._queue.put((copied_last, None, self._sink))
            self._sink = sink
            if sink is not None:
                self._ensure_thread_locked()
                if copied is not None:
                    self._queue.put((copied, None, sink))

    def open_dev(self, directory: str) -> str:
        """Open the dev trace file, once per process; later calls return the same path. Runs in the executor."""
        with self._lock:
            if self._dev_path is not None:
                return self._dev_path
            os.makedirs(directory, exist_ok=True)
            path = os.path.join(directory, datetime.now(timezone.utc).strftime(DEV_FILENAME_FORMAT))
            self._dev = open(path, "a", encoding="utf-8")  # noqa: SIM115 - closed by close()
            self._dev_path = path
            self._ensure_thread_locked()
        _LOGGER.info("Kitbash dev-mode trace at %s", path)
        return path

    # -- the writer --
    def _ensure_thread_locked(self) -> None:
        if self._thread is None or not self._thread.is_alive():
            self._thread = threading.Thread(target=self._run, name="kitbash-recorder", daemon=True)
            self._thread.start()

    def _run(self) -> None:
        while True:
            item = self._queue.get()
            if isinstance(item, _Marker):
                item.event.set()
                if item.stop:
                    return
                continue
            record, dev, sink = item
            if dev is not None:
                try:
                    dev.write(json.dumps(record, ensure_ascii=False) + "\n")
                    dev.flush()
                except Exception:  # noqa: BLE001 - a trace never breaks the house
                    self._warn("could not write the dev trace")
            if sink is not None:
                try:
                    sink(record)
                except Exception:  # noqa: BLE001 - a report never breaks the house
                    self._warn("the report sink failed")

    def _warn(self, message: str, *args: Any) -> None:
        # Once per recorder: a failing output must not flood the log, and a
        # warning that itself becomes a report record must not loop.
        if self._warned:
            return
        self._warned = True
        _LOGGER.warning("Kitbash recorder: " + message, *args, exc_info=True)

    def flush(self, timeout: float = 5.0) -> bool:
        """Block until everything queued before the call is written. For the executor."""
        marker = _Marker()
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                return True
            self._queue.put(marker)
        return marker.event.wait(timeout)

    def close(self, timeout: float = 5.0) -> bool:
        """End both outputs: drain the queue, close the dev file, stop the writer. For the executor."""
        marker = _Marker(stop=True)
        with self._lock:
            dev, self._dev = self._dev, None
            self._sink = None
            thread = self._thread
            running = thread is not None and thread.is_alive()
            if running:
                self._queue.put(marker)
        done = marker.event.wait(timeout) if running else True
        if done:
            if running:
                thread.join(timeout)
            with self._lock:
                if self._thread is thread:
                    self._thread = None
        if dev is not None:
            try:
                dev.close()
            except OSError:
                self._warn("could not close the dev trace")
        return done


RECORDER = Recorder()


class Tracer:
    """One accessory's front onto a recorder. ``Tracer(name, None)`` is disabled for good."""

    def __init__(self, name: str, recorder: Recorder | None = None) -> None:
        self.name = name
        self._recorder = recorder

    @property
    def enabled(self) -> bool:
        """Dynamic: a recorder switched on mid-run enables every live tracer over it."""
        recorder = self._recorder
        return recorder is not None and recorder.enabled

    def __call__(self, message: str, *args: object) -> None:
        """A text line: a ``note`` record."""
        recorder = self._recorder
        if recorder is None or not recorder.enabled:
            return
        try:
            text = message % args if args else str(message)
        except Exception:  # noqa: BLE001 - a bad format never raises into the caller
            text = f"{message} {args!r}"
        recorder.record(self.name, "note", {"text": text})

    def event(self, kind: str, **fields: Any) -> None:
        """A structured record of ``kind``."""
        recorder = self._recorder
        if recorder is None or not recorder.enabled:
            return
        recorder.record(self.name, kind, fields)

    def child(self, name: str) -> Tracer:
        """A tracer for a part, on the same recorder."""
        return Tracer(name, self._recorder)


# -- where the dev trace goes --
def logs_dir_from_marker(text: str) -> str | None:
    """The value of the marker's first ``logs_dir:`` line, stripped; ``None`` without one."""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith(MARKER_LOGS_DIR):
            return line[len(MARKER_LOGS_DIR):].strip() or None
    return None


def logs_dir(config_path: Callable[..., str], marker_text: str | None) -> str:
    """The marker's ``logs_dir:``, else ``<config>/kitbash/logs``."""
    return (logs_dir_from_marker(marker_text) if marker_text else None) or config_path(DOMAIN, "logs")
