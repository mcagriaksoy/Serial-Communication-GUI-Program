# -*- coding: utf-8 -*-
"""Unit tests for auto-reconnect handling in :class:`src.main_window.MainWindow`."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import src.main_window as main_window
from src.constants import DEFAULT_SETTINGS
from src.settings_store import SettingsStore
from src.translations import Translator


class _FakeTimer:
    def __init__(self) -> None:
        self.started = False
        self.stopped = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> None:
        self.stopped = True
        self.started = False

    def isActive(self) -> bool:
        return self.started


class _FakeText:
    def __init__(self) -> None:
        self.text = ""

    def setPlainText(self, text: str) -> None:
        self.text = text


def _make_window(auto_reconnect: bool):
    settings = SettingsStore.__new__(SettingsStore)
    settings._path = Path("/tmp/unused-settings.json")
    settings._data = dict(DEFAULT_SETTINGS, auto_reconnect=auto_reconnect)

    window = SimpleNamespace(
        settings=settings,
        translator=Translator("en"),
        _current_port="/dev/ttyUSB0",
        _connected=True,
        _worker=None,
        _thread=None,
        _serial=None,
        _reconnect_timer=_FakeTimer(),
        ui=SimpleNamespace(
            options_textEdit=_FakeText(),
            status_label=SimpleNamespace(setText=lambda _t: None),
            statusDot=SimpleNamespace(),
            start_button=SimpleNamespace(setText=lambda _t: None),
        ),
        _ansi=SimpleNamespace(reset=lambda: None),
        _set_config_enabled=lambda _enabled: None,
        _set_status=lambda _state: None,
        _set_dynamic_property=lambda *_args: None,
        _start_worker=lambda port: None,
        _open_serial=lambda port: None,
        _disconnect=lambda: MainWindow_disconnect(window),
    )
    return window


def MainWindow_disconnect(window) -> None:
    window._connected = False
    window._worker = None
    window._thread = None
    window._serial = None


def test_auto_reconnect_off_shows_warning_and_disconnects(monkeypatch):
    warnings: list[tuple] = []
    monkeypatch.setattr(
        main_window.QMessageBox, "warning", lambda *args: warnings.append(args)
    )
    window = _make_window(auto_reconnect=False)

    main_window.MainWindow._on_serial_error(window, "device disconnected")

    assert len(warnings) == 1
    assert window._connected is False
    assert window._reconnect_timer.started is False


def test_auto_reconnect_on_starts_retry_timer_without_warning(monkeypatch):
    warnings: list[tuple] = []
    monkeypatch.setattr(
        main_window.QMessageBox, "warning", lambda *args: warnings.append(args)
    )
    window = _make_window(auto_reconnect=True)

    main_window.MainWindow._on_serial_error(window, "device disconnected")

    assert warnings == []
    assert window._connected is False
    assert window._reconnect_timer.started is True
    assert window._current_port == "/dev/ttyUSB0"
    assert "ttyUSB0" in window.ui.options_textEdit.text


def test_retry_reconnect_keeps_timer_on_failure_and_stops_on_success():
    window = _make_window(auto_reconnect=True)
    opened: list[str] = []
    started: list[str] = []

    def fail(port):
        opened.append(port)
        raise OSError("no such device")

    window._open_serial = fail
    window._start_worker = started.append
    window._reconnect_timer.started = True

    main_window.MainWindow._retry_reconnect(window)
    assert opened == ["/dev/ttyUSB0"]
    assert window._reconnect_timer.started is True
    assert started == []

    window._open_serial = lambda port: opened.append(port)
    main_window.MainWindow._retry_reconnect(window)
    assert opened[-1] == "/dev/ttyUSB0"
    assert window._reconnect_timer.started is False
    assert started == ["/dev/ttyUSB0"]


def test_cancel_reconnect_stops_timer():
    window = _make_window(auto_reconnect=True)
    window._reconnect_timer.started = True

    main_window.MainWindow._cancel_reconnect(window)

    assert window._reconnect_timer.started is False
