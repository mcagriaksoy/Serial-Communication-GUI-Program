"""Exercise Flow import without opening a file picker or a serial port."""

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.macros import load_flow, save_flow
from src.main_window import MainWindow
from src.sequence_dialog import SequenceDialog
from src.settings_store import SettingsStore


def test_import_only_replaces_saved_scripts_and_steps_on_save(monkeypatch, tmp_path):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setattr("src.main_window.available_ports", lambda: [])
    app = QApplication.instance() or QApplication([])
    settings = SettingsStore(tmp_path / "settings.json")
    window = MainWindow(settings)
    backup = tmp_path / "flow.json"
    steps = [{"type": "macro", "name": "Example"}]
    exported = tmp_path / "edited.json"
    warnings = []
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(backup), ""))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(exported), ""))
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args))

    def import_then_save(dialog):
        save_flow(backup, [{"name": "Example", "script": "AT"}], steps, True)
        dialog._import_json()
        assert dialog.current_sequence() == steps
        assert "Example" in dialog._palette.item(0).text()
        assert window._macros[0]["name"] != "Example"

        backup.write_text("{", encoding="utf-8")
        dialog._import_json()
        assert len(warnings) == 1
        assert dialog.current_sequence() == steps
        dialog._append_step({"type": "clear"})
        dialog._export_json()
        assert load_flow(exported)[1] == steps + [{"type": "clear"}]
        dialog._handle_save()

    monkeypatch.setattr(SequenceDialog, "exec", import_then_save)
    try:
        window._open_sequence_dialog()
        app.processEvents()
        assert window._macro_buttons[0].text() == "Example"
        saved = SettingsStore(settings.path)
        assert saved.get("macros")[0]["script"] == "AT"
        assert saved.get("sequence") == steps + [{"type": "clear"}]
        assert saved.get("sequence_repeat") is True
    finally:
        window.close()
