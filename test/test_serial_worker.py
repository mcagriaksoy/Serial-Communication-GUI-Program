# -*- coding: utf-8 -*-
"""Unit tests for :mod:`src.serial_worker` using a fake serial port."""

from __future__ import annotations

import sys
from pathlib import Path

from serial import SerialException

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.serial_worker import SerialReader, format_hex


class _FakeSerial:
    """Minimal stand-in for :class:`serial.Serial`."""

    def __init__(self, chunks: list[bytes], reader_ref: list[SerialReader] | None = None):
        self._chunks = list(chunks)
        self._reader_ref = reader_ref
        self.in_waiting = 0

    def read(self, size: int = 1) -> bytes:
        if not self._chunks:
            if self._reader_ref:
                self._reader_ref[0].stop()
            return b""
        chunk = self._chunks.pop(0)
        self.in_waiting = len(self._chunks[0]) if self._chunks else 0
        return chunk


class _FailingSerial:
    in_waiting = 0

    def read(self, size: int = 1) -> bytes:
        raise SerialException("device disconnected")


def test_serial_reader_emits_data_and_finished():
    ref: list[SerialReader] = []
    reader = SerialReader(_FakeSerial([b"hello ", b"world"], ref), batch_interval_ms=0)
    ref.append(reader)

    received: list[str] = []
    finished: list[bool] = []
    reader.data_received.connect(received.append)
    reader.finished.connect(lambda: finished.append(True))

    reader.run()

    assert received == ["hello ", "world"]
    assert finished == [True]
    assert not reader.running


def test_serial_reader_batches_rapid_chunks():
    ref: list[SerialReader] = []
    reader = SerialReader(_FakeSerial([b"a", b"b", b"c"], ref), batch_interval_ms=5000)
    ref.append(reader)

    received: list[str] = []
    reader.data_received.connect(received.append)

    reader.run()

    assert received == ["abc"]


def test_serial_reader_holds_partial_ansi_escape_until_next_chunk():
    ref: list[SerialReader] = []
    reader = SerialReader(_FakeSerial([b"ok\x1b[33", b"mhi\x1b[0m"], ref), batch_interval_ms=0)
    ref.append(reader)

    received: list[str] = []
    reader.data_received.connect(received.append)

    reader.run()

    assert received == ["ok", "\x1b[33mhi\x1b[0m"]


def test_serial_reader_flushes_pending_escape_on_exit():
    ref: list[SerialReader] = []
    reader = SerialReader(_FakeSerial([b"abc\x1b[3"], ref), batch_interval_ms=0)
    ref.append(reader)

    received: list[str] = []
    reader.data_received.connect(received.append)

    reader.run()

    assert received == ["abc", "\x1b[3"]


def test_serial_reader_emits_error_on_serial_exception():
    reader = SerialReader(_FailingSerial())

    errors: list[str] = []
    finished: list[bool] = []
    reader.error_occurred.connect(errors.append)
    reader.finished.connect(lambda: finished.append(True))

    reader.run()

    assert errors == ["device disconnected"]
    assert finished == [True]


def test_serial_reader_stop_updates_running_property():
    reader = SerialReader(_FakeSerial([]))
    assert reader.running
    reader.stop()
    assert not reader.running


def test_hex_view_preserves_binary_data_across_reads():
    ref: list[SerialReader] = []
    port = _FakeSerial([b"Hello\n", b"\x00\xff\x80\x1b[31"], ref)
    reader = SerialReader(port, batch_interval_ms=5000)
    ref.append(reader)
    raw, text = [], []
    reader.raw_received.connect(raw.append)
    reader.data_received.connect(text.append)
    reader.set_raw_mode(True)
    reader.run()

    assert text == []
    assert raw == [b"Hello\n\x00\xff\x80\x1b[31"]
    assert format_hex(raw[0]) == "48 65 6C 6C 6F 0A 00 FF 80 1B 5B 33 31"


def test_mode_changes_keep_buffered_data_in_order():
    class SwitchingSerial:
        def read(self, size):
            mode, chunk = next(reads)
            reader.set_raw_mode(mode)
            if not chunk:
                reader.stop()
            return chunk

    reads = iter([(False, b"hi\x1b["), (True, b"\xff"), (False, b"ok"), (False, b"")])
    reader = SerialReader(SwitchingSerial(), batch_interval_ms=5000)
    received = []
    reader.data_received.connect(received.append)
    reader.raw_received.connect(received.append)
    reader.run()

    assert received == ["hi\x1b[", b"\xff", "ok"]
