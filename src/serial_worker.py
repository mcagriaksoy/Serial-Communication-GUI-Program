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

# A trailing, possibly incomplete ANSI escape sequence is withheld until the
# next read so that colour codes are not split across two emissions.
_PARTIAL_ESCAPE_RE = re.compile(r"\x1b(?:\[[0-9;?]*)?$")


HEX_COLUMNS = 16


def format_hex(data: bytes, column: int = 0) -> str:
    """Continue a hex dump at the current byte column, independent of read boundaries."""
    parts = []
    start = 0
    while start < len(data):
        if column == HEX_COLUMNS:
            parts.append("\n")
            column = 0
        elif column:
            parts.append(" ")
        end = min(start + HEX_COLUMNS - column, len(data))
        parts.append(data[start:end].hex(" "))
        column += end - start
        start = end
    return "".join(parts).upper()


class SerialReader(QObject):
    """Read from a serial device in the background and emit text or raw bytes."""

    data_received = Signal(str)
    raw_received = Signal(bytes)
    error_occurred = Signal(str)
    finished = Signal()

    def __init__(
        self,
        serial_port: "Serial",
        encoding: str = "utf-8",
        batch_interval_ms: float = 16.0,
        max_batch_chars: int = 4096,
    ) -> None:
        super().__init__()
        self._serial = serial_port
        self._encoding = encoding
        self._batch_interval = max(0.0, batch_interval_ms / 1000.0)
        self._max_batch_chars = max(1, max_batch_chars)
        self._stop = threading.Event()
        self._raw_mode = threading.Event()
        self._raw_buffer = bytearray()
        self._pending = ""
        self._out_buffer: list[str] = []
        self._out_len = 0
        self._last_emit = 0.0

    # -- control -----------------------------------------------------------
    def stop(self) -> None:
        """Ask the worker loop to exit at the next opportunity."""
        self._stop.set()

    def set_raw_mode(self, enabled: bool) -> None:
        """Switch at the next read. Only the worker thread touches the buffers."""
        if enabled:
            self._raw_mode.set()
        else:
            self._raw_mode.clear()

    @property
    def running(self) -> bool:
        return not self._stop.is_set()

    def _flush_buffer(self, *, finish_text: bool = False) -> None:
        if finish_text and self._pending:
            self._out_buffer.append(self._pending)
            self._pending = ""
        if self._raw_buffer:
            self.raw_received.emit(bytes(self._raw_buffer))
            self._raw_buffer.clear()
            self._last_emit = time.monotonic()
        if not self._out_buffer:
            return
        payload = "".join(self._out_buffer)
        self._out_buffer.clear()
        self._out_len = 0
        self._last_emit = time.monotonic()
        self.data_received.emit(payload)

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

                if chunk and self._raw_mode.is_set():
                    if self._out_buffer or self._pending:
                        self._flush_buffer(finish_text=True)
                    self._raw_buffer.extend(chunk)
                elif chunk:
                    if self._raw_buffer:
                        self._flush_buffer()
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

                size = self._out_len + len(self._raw_buffer)
                if size and (
                    self._batch_interval == 0.0
                    or size >= self._max_batch_chars
                    or (time.monotonic() - self._last_emit) >= self._batch_interval
                ):
                    self._flush_buffer()
        finally:
            self._flush_buffer(finish_text=True)
            self.finished.emit()
