# -*- coding: utf-8 -*-
"""Background reader that pumps data from a serial port into Qt signals.

The worker runs inside a :class:`QThread` and never touches widgets directly;
it only emits signals.  Reads are performed in chunks using ``in_waiting`` so a
fast device does not turn into thousands of tiny 1-byte reads.
"""

from __future__ import annotations

import re
import threading
import time

from PySide6.QtCore import QObject, Signal

try:  # pragma: no cover - import guard mirrors the rest of the app
    from serial import Serial, SerialException
except ImportError:  # pragma: no cover
    Serial = object  # type: ignore[assignment]
    SerialException = Exception  # type: ignore[assignment]

from .session_log import SessionLog

# A trailing, possibly incomplete ANSI escape sequence is withheld until the
# next read so that colour codes are not split across two emissions.
_PARTIAL_ESCAPE_RE = re.compile(r"\x1b(?:\[[0-9;?]*)?$")


class SerialReader(QObject):
    """Read from a serial device in the background and emit received text."""

    data_received = Signal(str)
    error_occurred = Signal(str)
    log_failed = Signal(str)
    finished = Signal()

    def __init__(
        self,
        serial_port: "Serial",
        encoding: str = "utf-8",
        batch_interval_ms: float = 16.0,
        max_batch_chars: int = 4096,
        log: SessionLog | None = None,
    ) -> None:
        super().__init__()
        self._serial = serial_port
        self._encoding = encoding
        self._batch_interval = max(0.0, batch_interval_ms / 1000.0)
        self._max_batch_chars = max(1, max_batch_chars)
        self._stop = threading.Event()
        self._pending = ""
        self._out_buffer: list[str] = []
        self._out_len = 0
        self._last_emit = 0.0
        self._log = log

    # -- control -----------------------------------------------------------
    def stop(self) -> None:
        """Ask the worker loop to exit at the next opportunity."""
        self._stop.set()

    @property
    def running(self) -> bool:
        return not self._stop.is_set()

    def _flush_buffer(self) -> None:
        if not self._out_buffer:
            return
        payload = "".join(self._out_buffer)
        self._out_buffer.clear()
        self._out_len = 0
        self._last_emit = time.monotonic()
        self.data_received.emit(payload)

    # -- logging -----------------------------------------------------------
    def _write_log(self, chunk: bytes) -> None:
        if self._log is None:
            return
        try:
            self._log.write(chunk)
        except OSError as exc:
            # Logging must never interrupt the live terminal.
            self._close_log()
            self.log_failed.emit(str(exc))

    def _close_log(self) -> None:
        log, self._log = self._log, None
        if log is None:
            return
        try:
            log.close()
        except OSError:
            pass

    # -- main loop ---------------------------------------------------------
    def run(self) -> None:
        """Read until :meth:`stop` is called or the port errors out."""
        self._last_emit = time.monotonic()
        try:
            while not self._stop.is_set():
                try:
                    waiting = getattr(self._serial, "in_waiting", 0) or 0
                    chunk = self._serial.read(max(1, waiting))
                except SerialException as exc:
                    self._flush_buffer()
                    self.error_occurred.emit(str(exc))
                    break
                except Exception as exc:  # pragma: no cover - defensive
                    self._flush_buffer()
                    self.error_occurred.emit(str(exc))
                    break

                if not chunk:
                    if self._out_buffer and (time.monotonic() - self._last_emit) >= self._batch_interval:
                        self._flush_buffer()
                    continue

                self._write_log(chunk)
                text = self._pending + chunk.decode(self._encoding, errors="replace")
                partial = _PARTIAL_ESCAPE_RE.search(text)
                if partial:
                    self._pending = text[partial.start():]
                    text = text[:partial.start()]
                else:
                    self._pending = ""

                if text:
                    self._out_buffer.append(text)
                    self._out_len += len(text)
                    if (
                        self._batch_interval == 0.0
                        or self._out_len >= self._max_batch_chars
                        or (time.monotonic() - self._last_emit) >= self._batch_interval
                    ):
                        self._flush_buffer()
        finally:
            self._close_log()
            if self._pending:
                self._out_buffer.append(self._pending)
                self._pending = ""
            self._flush_buffer()
            self.finished.emit()
