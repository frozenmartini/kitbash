"""The Report Log's episode file writer (pure: standard library only).

One episode is the run between the Report Log switch going on and off. It is written to
``<directory>/<prefix>-<UTC YYYYmmdd-HHMMSS>.jsonl``; a part that reaches ``max_bytes``
continues in ``_p2.jsonl``, ``_p3.jsonl`` and so on. This module writes the lines it is
given. It never masks and never decides what a line says.

Every method takes one lock and may do file I/O, so callers run it in the executor or on
the writer thread, never on the event loop.
"""

from __future__ import annotations

import logging
import os
import re
import threading
import time

_LOGGER = logging.getLogger(__name__)

DEFAULT_MAX_BYTES = 8 * 1024 * 1024
PREFIX = "kitbash-report"
README_NAME = "README.txt"

_README = """\
Kitbash report files
====================

Each kitbash-report-*.jsonl file here is one report episode: everything kitbash
recorded between turning the "Report Log" switch on and turning it off. There is
one file per switch-on. A Home Assistant restart carries on in the same file,
and a file that reaches {max_mb} MB carries on in _p2, _p3, ... parts.

Each line is one JSON object, in the order things happened. Names and entity
ids in a report are masked: only the first letter is kept and the rest is
replaced by asterisks.

Turning the switch off ends the report. The files stay until you delete them.
Kitbash never deletes a report.

A HACS update or reinstall replaces this folder and deletes any report still in it: move a report out before updating if it matters.
"""


class ReportLog:
    """One file per switch-on episode, appended to across restarts.

    ``start()`` begins an episode and returns its stem for the caller to keep;
    ``resume(stem)`` re-attaches to it after a restart; ``stop()`` ends it; ``close()``
    only releases the file, leaving the episode in force for the next start.
    """

    def __init__(
        self,
        directory: str,
        *,
        prefix: str = PREFIX,
        max_bytes: int = DEFAULT_MAX_BYTES,
        clock=time.gmtime,
    ) -> None:
        self._directory = directory
        self._prefix = prefix
        self._max_bytes = max_bytes
        self._clock = clock
        self._lock = threading.Lock()
        self._handle = None
        self._written = 0
        self._part = 1
        self._path: str | None = None
        self._stem: str | None = None

    @property
    def active(self) -> bool:
        """Whether an episode is in force (a file may be momentarily closed)."""
        return self._stem is not None

    @property
    def stem(self) -> str | None:
        """The episode's name, or None."""
        return self._stem

    @property
    def path(self) -> str | None:
        """The part currently being written, or None."""
        return self._path

    def start(self) -> str:
        """Begin a new episode and return its stem; already active: return the stem."""
        with self._lock:
            if self._stem is not None:
                return self._stem
            os.makedirs(self._directory, exist_ok=True)
            self._write_readme()
            base = f"{self._prefix}-{time.strftime('%Y%m%d-%H%M%S', self._clock())}"
            stem, nth = base, 1
            # The name is reserved by creating the file exclusively, not by looking, so two
            # starts in one second cannot both claim it.
            while True:
                try:
                    os.close(
                        os.open(
                            os.path.join(self._directory, f"{stem}.jsonl"),
                            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                            0o644,
                        )
                    )
                    break
                except FileExistsError:
                    nth += 1
                    stem = f"{base}-{nth}"
            self._stem = stem
            try:
                self._open_locked(1)
            except OSError:
                self._stem = None  # as in ``resume``: no file, no episode (the switch stays off)
                raise
            return stem

    def resume(self, stem: str) -> None:
        """Re-attach to an episode, appending to its latest part.

        Raises FileNotFoundError when no file of that stem is on disk; the episode is
        then not active and the caller ends it.
        """
        with self._lock:
            self._close_locked()
            self._stem = None
            part = self._latest_part(stem)
            if part is None:
                raise FileNotFoundError(f"no report file for episode {stem}")
            self._stem = stem
            try:
                self._write_readme()
                self._open_locked(part)
            except OSError:
                self._stem = None
                raise

    def write_line(self, line: str) -> None:
        """Append one line and flush. A no-op while no episode is active."""
        with self._lock:
            if self._stem is None:
                return
            try:
                if self._handle is None:
                    self._open_locked(self._latest_part(self._stem) or 1)
                if self._written >= self._max_bytes:
                    self._open_locked(self._part + 1)
                encoded = line + "\n"
                self._handle.write(encoded)
                self._handle.flush()
                self._written += len(encoded.encode("utf-8"))
            except OSError as err:
                # A diagnostic never takes its caller down. The episode stays; the next
                # line tries the file again.
                _LOGGER.warning("Report log write failed: %s", err)
                self._close_locked()

    def stop(self) -> None:
        """End the episode. The next start gets a new file."""
        with self._lock:
            self._close_locked()
            self._path = None
            self._stem = None

    def close(self) -> None:
        """Release the file but keep the episode in force (an unload or a stop of Home Assistant)."""
        with self._lock:
            self._close_locked()

    # ------------------------------------------------------------------ #
    # Locked internals
    # ------------------------------------------------------------------ #
    def _part_path(self, stem: str, part: int) -> str:
        name = f"{stem}.jsonl" if part == 1 else f"{stem}_p{part}.jsonl"
        return os.path.join(self._directory, name)

    def _latest_part(self, stem: str) -> int | None:
        """The highest existing part of the stem, or None when no file of it exists."""
        pattern = re.compile(rf"^{re.escape(stem)}(?:_p(\d+))?\.jsonl$")
        latest = None
        try:
            names = os.listdir(self._directory)
        except OSError:
            return None
        for name in names:
            match = pattern.match(name)
            if match:
                part = int(match.group(1)) if match.group(1) else 1
                latest = part if latest is None else max(latest, part)
        return latest

    def _open_locked(self, part: int) -> None:
        self._close_locked()
        os.makedirs(self._directory, exist_ok=True)
        path = self._part_path(self._stem, part)
        self._handle = open(path, "a", encoding="utf-8")
        self._written = os.path.getsize(path)
        self._part = part
        self._path = path

    def _write_readme(self) -> None:
        path = os.path.join(self._directory, README_NAME)
        if os.path.exists(path):
            return
        try:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(_README.format(max_mb=self._max_bytes // (1024 * 1024)))
        except OSError:  # the report still works without it
            pass

    def _close_locked(self) -> None:
        if self._handle is not None:
            try:
                self._handle.close()
            except OSError:
                pass
        self._handle = None
