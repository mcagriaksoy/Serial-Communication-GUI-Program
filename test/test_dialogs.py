# -*- coding: utf-8 -*-
"""Offscreen unit tests for :mod:`src.settings_dialog` and :mod:`src.sequence_dialog`."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QInputDialog

from src.constants import DEFAULT_FONT_SIZE, DEFAULT_SETTINGS
from src.sequence_dialog import SequenceDialog
from src.settings_dialog import PreferencesDialog
from src.settings_store import SettingsStore
from src.translations import Translator


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def store(tmp_path):
    return SettingsStore(tmp_path / "settings.json")


# --------------------------------------------------------------------------
# PreferencesDialog
# --------------------------------------------------------------------------
def test_preferences_load_values_populates_widgets(qapp, store):
    dialog = PreferencesDialog(store)
    family = QFontDatabase.families()[0]

    dialog._load_values(
        {
            "theme": "dark",
            "terminal_theme": "light",
            "language": "tr",
            "font_family": family,
            "font_size": 14,
            "max_lines": 10_000,
            "auto_scroll": False,
            "line_wrap": False,
            "encoding": "latin-1",
            "timestamp_format": "sec",
            "remember_port": False,
            "local_echo": True,
            "timestamps": True,
        }
    )

    assert dialog._theme_combo.currentIndex() == 1
    assert dialog._term_theme_combo.currentIndex() == 2
    assert dialog._lang_combo.currentIndex() == 1
    assert dialog._font_combo.currentFont().family() == family
    assert dialog._font_size_spin.value() == 14
    assert dialog._max_lines_spin.value() == 10_000
    assert dialog._auto_scroll_cb.isChecked() is False
    assert dialog._line_wrap_cb.isChecked() is False
    assert dialog._encoding_combo.currentIndex() == 2
    assert dialog._ts_format_combo.currentIndex() == 1
    assert dialog._remember_port_cb.isChecked() is False
    assert dialog._local_echo_cb.isChecked() is True
    assert dialog._timestamps_cb.isChecked() is True


def test_preferences_load_values_falls_back_on_unknown_values(qapp, store):
    dialog = PreferencesDialog(store)

    dialog._load_values(
        {
            "theme": "neon",
            "terminal_theme": "neon",
            "language": "xx",
            "encoding": "ebcdic",
            "timestamp_format": "fortnight",
        }
    )

    assert dialog._theme_combo.currentIndex() == 0
    assert dialog._term_theme_combo.currentIndex() == 0
    assert dialog._lang_combo.currentIndex() == 0
    assert dialog._encoding_combo.currentIndex() == 0
    assert dialog._ts_format_combo.currentIndex() == 0


def test_preferences_restore_defaults_button_resets_widgets(qapp, tmp_path):
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    store.update(
        {
            "theme": "dark",
            "language": "tr",
            "font_size": 20,
            "max_lines": 20_000,
            "auto_scroll": False,
            "line_wrap": False,
            "encoding": "ascii",
            "timestamp_format": "sec",
            "remember_port": False,
            "local_echo": True,
            "timestamps": True,
        }
    )
    dialog = PreferencesDialog(store)

    box = dialog.findChild(QDialogButtonBox)
    reset_btn = next(
        btn
        for btn in box.buttons()
        if box.buttonRole(btn) == QDialogButtonBox.ButtonRole.ResetRole
    )
    reset_btn.click()

    assert dialog._theme_combo.currentIndex() == 0
    assert dialog._lang_combo.currentIndex() == 0
    assert dialog._font_size_spin.value() == DEFAULT_FONT_SIZE
    assert dialog._max_lines_spin.value() == DEFAULT_SETTINGS["max_lines"]
    assert dialog._auto_scroll_cb.isChecked() is True
    assert dialog._line_wrap_cb.isChecked() is True
    assert dialog._encoding_combo.currentIndex() == 0
    assert dialog._ts_format_combo.currentIndex() == 0
    assert dialog._remember_port_cb.isChecked() is True
    assert dialog._local_echo_cb.isChecked() is False
    assert dialog._timestamps_cb.isChecked() is False


def test_preferences_accept_saves_to_settings_store(qapp, tmp_path):
    path = tmp_path / "settings.json"
    store = SettingsStore(path)
    dialog = PreferencesDialog(store)
    family = QFontDatabase.families()[0]

    dialog._theme_combo.setCurrentIndex(2)  # light
    dialog._term_theme_combo.setCurrentIndex(1)  # dark
    dialog._lang_combo.setCurrentIndex(1)  # tr
    dialog._font_combo.setCurrentFont(family)
    dialog._font_size_spin.setValue(13)
    dialog._max_lines_spin.setValue(7_500)
    dialog._auto_scroll_cb.setChecked(False)
    dialog._line_wrap_cb.setChecked(False)
    dialog._encoding_combo.setCurrentIndex(1)  # ascii
    dialog._ts_format_combo.setCurrentIndex(1)  # sec
    dialog._remember_port_cb.setChecked(False)
    dialog._local_echo_cb.setChecked(True)
    dialog._timestamps_cb.setChecked(True)

    dialog._on_accept()

    expected = {
        "theme": "light",
        "terminal_theme": "dark",
        "language": "tr",
        "font_family": family,
        "font_size": 13,
        "max_lines": 7_500,
        "auto_scroll": False,
        "line_wrap": False,
        "encoding": "ascii",
        "timestamp_format": "sec",
        "remember_port": False,
        "local_echo": True,
        "timestamps": True,
    }
    assert {key: store.get(key) for key in expected} == expected
    assert dialog.result() == QDialog.DialogCode.Accepted

    reloaded = SettingsStore(path)
    assert {key: reloaded.get(key) for key in expected} == expected


# --------------------------------------------------------------------------
# SequenceDialog
# --------------------------------------------------------------------------
def _make_sequence_dialog(sequence=None, repeat=False, macros=None):
    saved: list[tuple] = []
    ran: list[tuple] = []
    stopped: list[bool] = []
    dialog = SequenceDialog(
        macros if macros is not None else [{"name": "Status", "script": "AT+STATUS?"}],
        sequence if sequence is not None else [],
        repeat,
        Translator("en"),
        on_save=lambda seq, rep, _macros: saved.append((seq, rep)),
        on_run=lambda seq, rep: ran.append((seq, rep)),
        on_stop=lambda: stopped.append(True),
    )
    return dialog, saved, ran, stopped


def _palette_item(dialog, predicate):
    for row in range(dialog._palette.count()):
        item = dialog._palette.item(row)
        if predicate(item):
            return item
    raise AssertionError("palette item not found")


def test_sequence_dialog_loads_and_normalizes_initial_sequence(qapp):
    raw = [
        "invalid",
        {"type": "macro", "name": "Status"},
        {"type": "delay", "ms": 999_999_999},
        {"type": "send", "text": "AT+PING"},
        {"type": "clear"},
    ]
    dialog, _, _, _ = _make_sequence_dialog(sequence=raw)

    assert dialog._seq_list.count() == 4
    assert dialog.current_sequence() == [
        {"type": "macro", "name": "Status"},
        {"type": "delay", "ms": 60_000},
        {"type": "send", "text": "AT+PING"},
        {"type": "clear"},
    ]


def test_sequence_dialog_palette_skips_empty_scripts(qapp):
    macros = [
        {"name": "Status", "script": "AT+STATUS?"},
        {"name": "Empty", "script": "   "},
    ]
    dialog, _, _, _ = _make_sequence_dialog(macros=macros)

    labels = [dialog._palette.item(i).text() for i in range(dialog._palette.count())]
    assert len(labels) == 4  # 1 script + delay + send + clear
    assert "[Script]  Status" in labels
    assert not any("Empty" in label for label in labels)


def test_sequence_dialog_adds_steps_and_removes_selected(qapp, monkeypatch):
    dialog, _, _, _ = _make_sequence_dialog()

    macro_item = _palette_item(dialog, lambda i: i.text() == "[Script]  Status")
    clear_item = _palette_item(dialog, lambda i: i.text() == "[Action]  Clear terminal")
    delay_item = _palette_item(dialog, lambda i: i.text().startswith("[Delay]"))
    send_item = _palette_item(dialog, lambda i: i.text().startswith("[Send]"))

    dialog._add_from_palette(macro_item)
    dialog._add_from_palette(clear_item)
    monkeypatch.setattr(QInputDialog, "getInt", staticmethod(lambda *a, **k: (250, True)))
    dialog._add_from_palette(delay_item)
    monkeypatch.setattr(
        QInputDialog, "getText", staticmethod(lambda *a, **k: ("AT+OK", True))
    )
    dialog._add_from_palette(send_item)

    assert dialog.current_sequence() == [
        {"type": "macro", "name": "Status"},
        {"type": "clear"},
        {"type": "delay", "ms": 250},
        {"type": "send", "text": "AT+OK"},
    ]

    dialog._seq_list.setCurrentRow(1)
    dialog._remove_selected()

    assert dialog.current_sequence() == [
        {"type": "macro", "name": "Status"},
        {"type": "delay", "ms": 250},
        {"type": "send", "text": "AT+OK"},
    ]


def test_sequence_dialog_ignores_cancelled_or_empty_inputs(qapp, monkeypatch):
    dialog, _, _, _ = _make_sequence_dialog()
    delay_item = _palette_item(dialog, lambda i: i.text().startswith("[Delay]"))
    send_item = _palette_item(dialog, lambda i: i.text().startswith("[Send]"))

    monkeypatch.setattr(QInputDialog, "getInt", staticmethod(lambda *a, **k: (250, False)))
    dialog._add_from_palette(delay_item)
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("", True)))
    dialog._add_from_palette(send_item)
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("AT", False)))
    dialog._add_from_palette(send_item)

    assert dialog.current_sequence() == []
    assert dialog._seq_list.count() == 0


def test_sequence_dialog_current_sequence_returns_copies(qapp):
    dialog, _, _, _ = _make_sequence_dialog(
        sequence=[{"type": "macro", "name": "Status"}]
    )

    steps = dialog.current_sequence()
    steps[0]["name"] = "Changed"

    assert dialog.current_sequence() == [{"type": "macro", "name": "Status"}]


def test_sequence_dialog_save_and_run_invoke_callbacks(qapp):
    dialog, saved, ran, stopped = _make_sequence_dialog(
        sequence=[{"type": "clear"}], repeat=True
    )

    dialog._handle_save()
    assert saved == [([{"type": "clear"}], True)]
    assert dialog.result() == QDialog.DialogCode.Accepted

    dialog2, saved2, ran2, stopped2 = _make_sequence_dialog(
        sequence=[{"type": "send", "text": "AT"}], repeat=False
    )
    dialog2._handle_run()
    assert saved2 == [([{"type": "send", "text": "AT"}], False)]
    assert ran2 == [([{"type": "send", "text": "AT"}], False)]

    dialog2._stop_btn.click()
    assert stopped2 == [True]
