# -*- coding: utf-8 -*-
"""Tests for saving received serial data to a log file."""

from __future__ import annotations

import os
import sys
import threading
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication
from serial import SerialException

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.constants import DEFAULT_SETTINGS
from src.main_window import MainWindow
from src.serial_worker import SerialReader
from src.session_log import SessionLog
from src.settings_dialog import PreferencesDialog
from src.settings_store import SettingsStore


class _FakeSerial:
    """Serve *chunks*, then idle until closed, or raise if *fail* is set."""

    def __init__(self, chunks, fail=False):
        self._chunks = list(chunks)
        self._fail = fail
        self._closed = threading.Event()
        self.drained = threading.Event()
        self.in_waiting = 0
        self.is_open = True

    def read(self, size=1):
        if self._chunks:
            return self._chunks.pop(0)
        self.drained.set()
        if self._fail:
            raise SerialException("device disconnected")
        self._closed.wait(5)
        raise SerialException("port closed")

    def close(self):
        self.is_open = False
        self._closed.set()


class _BrokenLog:
    def __init__(self):
        self.closed = False

    def write(self, data):
        raise OSError("disk full")

    def close(self):
        self.closed = True
        raise OSError("disk full")


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def store(tmp_path):
    return SettingsStore(tmp_path / "settings.json")


@pytest.fixture
def warnings(monkeypatch):
    shown = []
    monkeypatch.setattr(
        "PySide6.QtWidgets.QMessageBox.warning", lambda *args: shown.append(args[2])
    )
    return shown


@pytest.fixture
def window(app, store, monkeypatch, warnings):
    monkeypatch.setattr("src.main_window.available_ports", lambda: [])
    win = MainWindow(store)
    yield win
    win.close()


def _run_reader(chunks, log):
    reader = SerialReader(_FakeSerial(chunks, fail=True), batch_interval_ms=0, log=log)
    received, failures, finished = [], [], []
    reader.data_received.connect(received.append)
    reader.log_failed.connect(failures.append)
    reader.finished.connect(lambda: finished.append(True))
    reader.run()
    return received, failures, finished


def _connect(window, chunks):
    port = _FakeSerial(chunks)
    window._serial = port
    window._start_worker("COM1")
    assert port.drained.wait(5)


@pytest.mark.parametrize(
    "chunks",
    [
        [b"caf\xc3", b"\xa9\r\n"],  # multi-byte character split across reads
        [b"ok\x1b[33"],  # unfinished escape sequence at the end
        [b"\x00\xff\r\n\n"],  # binary data and mixed line endings
    ],
)
def test_reader_logs_exact_bytes(tmp_path, chunks):
    path = tmp_path / "serial.log"
    log = SessionLog(str(path))
    _run_reader(chunks, log)
    assert path.read_bytes() == b"".join(chunks)
    with pytest.raises(ValueError):  # the reader closed the file
        log.write(b"x")


def test_log_failure_is_reported_once_and_reading_continues():
    log = _BrokenLog()
    received, failures, finished = _run_reader([b"one", b"two"], log)
    assert received == ["one", "two"]
    assert failures == ["disk full"]
    assert finished == [True]
    assert log.closed


def test_window_logs_whole_session_and_appends_on_reconnect(
    app, window, store, tmp_path
):
    path = tmp_path / "serial.log"
    store.update({"log_to_file": True, "log_file": str(path)})
    first = [b"line 1\nli", b"ne 2\n"] + [f"line {i}\n".encode() for i in range(3, 11)]
    first.append(b"partial")

    _connect(window, first)
    window._disconnect()
    # Complete before the GUI thread has processed the reader's queued signals.
    assert path.read_bytes() == b"".join(first)

    app.processEvents()
    assert "partial" in window.ui.data_textEdit.toPlainText()
    window._clear_terminal()  # the log does not depend on what is on screen

    _connect(window, [b"second session"])
    window._disconnect()
    assert path.read_bytes() == b"".join(first) + b"second session"


def test_logging_is_off_by_default(window, store, tmp_path):
    path = tmp_path / "serial.log"
    store.set("log_file", str(path))
    _connect(window, [b"data"])
    window._disconnect()
    assert not path.exists()


@pytest.mark.parametrize("log_file", ["", "missing/serial.log"])
def test_unusable_log_file_warns_and_still_connects(
    app, window, store, tmp_path, warnings, log_file
):
    store.update({"log_to_file": True, "log_file": log_file and str(tmp_path / log_file)})
    _connect(window, [b"still here"])
    assert window._connected
    assert len(warnings) == 1
    window._disconnect()
    app.processEvents()
    assert "still here" in window.ui.data_textEdit.toPlainText()


def test_preferences_save_and_restore_log_settings(app, store, warnings):
    dialog = PreferencesDialog(store)
    assert not dialog._log_cb.isChecked()
    assert not dialog._log_path_edit.isEnabled()

    dialog._log_cb.setChecked(True)
    dialog._on_accept()
    assert len(warnings) == 1
    assert store.get("log_to_file") is False

    dialog._log_path_edit.setText("serial.log")
    dialog._on_accept()
    assert store.get("log_to_file") is True
    assert store.get("log_file") == "serial.log"

    reopened = PreferencesDialog(store)
    assert reopened._log_cb.isChecked()
    assert reopened._log_path_edit.isEnabled()
    reopened._load_values(DEFAULT_SETTINGS)
    assert not reopened._log_cb.isChecked()
    assert reopened._log_path_edit.text() == ""
