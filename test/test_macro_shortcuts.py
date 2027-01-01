"""Exercise Quick Script shortcuts without a display or serial hardware."""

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


def test_quick_script_shortcuts_follow_current_buttons(monkeypatch, tmp_path):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setattr("src.main_window.available_ports", lambda: [])
    app = QApplication.instance() or QApplication([])
    settings = SettingsStore(tmp_path / "settings.json")
    settings.set("macros", [{"name": str(i), "script": "AT"} for i in range(5)])
    window = MainWindow(settings)
    runs, edits = [], []
    monkeypatch.setattr(window, "_run_macro", runs.append)
    monkeypatch.setattr(window, "_edit_macro", edits.append)
    try:
        window.show()
        window.activateWindow()
        editor = window.ui.send_data_text
        editor.setFocus()
        app.processEvents()
        for key in (Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_3, Qt.Key.Key_4, Qt.Key.Key_5):
            QTest.keyClick(editor, key, Qt.KeyboardModifier.ControlModifier)
        assert runs == [0, 1, 2, 3]

        tooltips = [btn.toolTip() for btn in window._macro_buttons]
        assert tooltips[:4] == [f"AT (Ctrl+{i})" for i in range(1, 5)]
        assert tooltips[4] == "AT"

        window._macros = [{"name": "Empty", "script": ""}]
        window._refresh_macro_bar()
        app.processEvents()
        QTest.keyClick(editor, Qt.Key.Key_1, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClick(editor, Qt.Key.Key_2, Qt.KeyboardModifier.ControlModifier)
        assert edits == [0]
        assert runs == [0, 1, 2, 3]
        assert window._macro_buttons[0].toolTip().endswith("(Ctrl+1)")
    finally:
        window.close()
