"""Exercise the terminal find bar without a display or serial hardware."""

import sys
from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.main_window import MainWindow
from src.settings_store import SettingsStore


@pytest.fixture
def window(monkeypatch, tmp_path):
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    monkeypatch.setattr("src.main_window.available_ports", lambda: [])
    app = QApplication.instance() or QApplication([])
    window = MainWindow(SettingsStore(tmp_path / "settings.json"))
    window.show()
    window.activateWindow()
    window.ui.send_data_text.setFocus()
    app.processEvents()
    yield window
    window.close()


def open_and_type(window, text):
    QTest.keyClick(window.ui.send_data_text, Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier)
    QTest.keyClicks(window._find_bar.input, text)


def highlighted(window):
    """Return the position and text of the highlighted match, if any."""
    selections = window.ui.data_textEdit.extraSelections()
    if not selections:
        return None
    cursor = selections[0].cursor
    return cursor.selectionStart(), cursor.selectedText()


def test_ctrl_f_opens_and_esc_closes(window):
    window._on_data_received("boot ok\n")
    bar = window._find_bar
    assert not bar.isVisible()

    open_and_type(window, "ok")
    assert bar.isVisible()
    assert highlighted(window) == (5, "ok")

    QTest.keyClick(bar.input, Qt.Key.Key_Escape)
    assert not bar.isVisible()
    assert highlighted(window) is None


def test_enter_and_shift_enter_jump_between_matches_and_wrap(window):
    window._on_data_received("err a\nERR b\nerr c\n")
    open_and_type(window, "err")
    field = window._find_bar.input
    assert highlighted(window) == (0, "err")

    for expected in ((6, "ERR"), (12, "err"), (0, "err")):
        QTest.keyClick(field, Qt.Key.Key_Return)
        assert highlighted(window) == expected
    for expected in ((12, "err"), (6, "ERR")):
        QTest.keyClick(field, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
        assert highlighted(window) == expected


def test_no_results_label(window):
    window._on_data_received("boot ok\n")
    open_and_type(window, "x")
    bar = window._find_bar
    assert bar._no_results.isVisible()
    assert highlighted(window) is None

    bar.input.clear()
    assert not bar._no_results.isVisible()


def test_repeated_spaces_can_be_found(window):
    window._on_data_received("temp:  21\n")
    open_and_type(window, "temp:  21")
    assert highlighted(window) is not None


def test_incoming_data_keeps_match_and_scroll_position(window):
    window._on_data_received("needle\n" + "line\n" * 500)
    scroll_bar = window.ui.data_textEdit.verticalScrollBar()
    open_and_type(window, "needle")
    position = scroll_bar.value()
    assert position < scroll_bar.maximum()

    window._on_data_received("more\n" * 50)
    assert highlighted(window) == (0, "needle")
    assert scroll_bar.value() == position

    QTest.keyClick(window._find_bar.input, Qt.Key.Key_Escape)
    window._on_data_received("more\n")
    assert scroll_bar.value() == scroll_bar.maximum()


def test_incoming_data_does_not_extend_match_at_end(window):
    window._on_data_received("AT+RST")
    open_and_type(window, "rst")
    window._on_data_received("ORE")
    assert highlighted(window) == (3, "RST")


def test_clearing_terminal_discards_match(window):
    window._on_data_received("boot ok\n")
    open_and_type(window, "ok")
    window._clear_terminal()
    assert not window._find_bar.has_match()

    window._on_data_received("ok again\n")
    QTest.keyClick(window._find_bar.input, Qt.Key.Key_Return)
    assert highlighted(window) == (0, "ok")
