"""Exercise the terminal search bar (Ctrl+F) offscreen."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.main_window import MainWindow
from src.settings_store import SettingsStore


def test_terminal_search_jumps_between_matches_and_closes_with_escape(monkeypatch, tmp_path):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setattr("src.main_window.available_ports", lambda: [])
    app = QApplication.instance() or QApplication([])
    settings = SettingsStore(tmp_path / "settings.json")
    window = MainWindow(settings)
    try:
        window.show()
        window.activateWindow()
        window.ui.data_textEdit.setPlainText("alpha one\nbeta alpha\ngamma alpha")
        window.ui.send_data_text.setFocus()
        app.processEvents()

        assert window._search_bar.isVisible() is False
        QTest.keyClick(window.ui.send_data_text, Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier)
        app.processEvents()
        assert window._search_bar.isVisible() is True
        assert QApplication.focusWidget() is window._search_edit

        QTest.keyClicks(window._search_edit, "alpha")
        app.processEvents()
        assert window._search_count.text() == "1/3"
        assert window.ui.data_textEdit.textCursor().selectedText() == "alpha"
        assert window.ui.data_textEdit.textCursor().selectionStart() == 0

        QTest.keyClick(window._search_edit, Qt.Key.Key_Return)
        assert window._search_count.text() == "2/3"
        assert window.ui.data_textEdit.textCursor().selectionStart() == 15

        QTest.keyClick(window._search_edit, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
        assert window._search_count.text() == "1/3"

        QTest.keyClick(window._search_edit, Qt.Key.Key_Return)
        QTest.keyClick(window._search_edit, Qt.Key.Key_Return)
        assert window._search_count.text() == "3/3"
        QTest.keyClick(window._search_edit, Qt.Key.Key_Return)
        assert window._search_count.text() == "1/3"

        QTest.keyClicks(window._search_edit, "zzz")
        app.processEvents()
        assert window._search_count.text() == "0/0"

        QTest.keyClick(window._search_edit, Qt.Key.Key_Escape)
        app.processEvents()
        assert window._search_bar.isVisible() is False
        assert QApplication.focusWidget() is window.ui.data_textEdit
    finally:
        window.close()
