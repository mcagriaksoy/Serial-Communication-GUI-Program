"""Exercise the terminal's HEX view without a display or serial hardware."""

import sys
from pathlib import Path
from unittest.mock import Mock, call

from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.main_window import MainWindow
from src.serial_worker import SerialReader
from src.settings_store import SettingsStore


def test_hex_view_keeps_rows_across_reads_and_switches_back_to_text(monkeypatch, tmp_path):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setattr("src.main_window.available_ports", lambda: [])
    app = QApplication.instance() or QApplication([])
    window = MainWindow(SettingsStore(tmp_path / "settings.json"))
    try:
        assert not window._hex_btn.isChecked()
        window._worker = Mock(spec=SerialReader)
        window._on_data_received("ready\n")
        window._hex_btn.click()
        window._on_data_received(b"\x00")
        window._on_data_received(bytes(range(1, 17)))
        window._hex_btn.click()
        window._on_data_received("\x1b[32mok\x1b[0m")
        app.processEvents()
        assert window._worker.set_raw_mode.call_args_list == [call(True), call(False)]
        assert window.ui.data_textEdit.toPlainText() == (
            "ready\n00 01 02 03 04 05 06 07 08 09 0A 0B 0C 0D 0E 0F\n10\nok"
        )
    finally:
        window.close()
