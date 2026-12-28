# -*- coding: utf-8 -*-
"""Window geometry persistence tests (offscreen Qt)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from src.main_window import MainWindow
from src.settings_store import SettingsStore


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_window_geometry_roundtrip(tmp_path):
    _app()
    path = tmp_path / "settings.json"
    store = SettingsStore(path)

    window = MainWindow(store)
    window.resize(820, 650)
    window.move(20, 30)
    window.close()

    reloaded = SettingsStore(path)
    assert reloaded.get("window_geometry")

    restored = MainWindow(reloaded)
    assert restored.size().width() == 820
    assert restored.size().height() == 650
    restored.close()


def test_invalid_saved_geometry_is_ignored(tmp_path):
    _app()
    store = SettingsStore(tmp_path / "settings.json")
    store.set("window_geometry", "not-base64-\u00e9")
    window = MainWindow(store)
    assert window.size().width() > 0
    window.close()
