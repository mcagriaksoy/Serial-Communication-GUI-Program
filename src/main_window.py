# -*- coding: utf-8 -*-
"""The main window controller.

This module wires the generated ``main_window`` UI to the serial worker,
settings store and menu actions.  It contains no UI layout code (that lives in
``ui/main_window.ui``) and no algorithm code (that lives in the helper
modules).
"""

from __future__ import annotations

import webbrowser

from PySide6.QtCore import QEvent, Qt, QThread, QTimer
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QWidget,
)

from . import actions
from .ansi import AnsiHtmlConverter
from .constants import (
    APP_DONATE_URL,
    BAUDRATE_LIST,
    DATA_BITS_LIST,
    DEFAULT_FONT_FAMILY,
    DEFAULT_FONT_SIZE,
    DEFAULT_THEME,
    FLOW_CONTROL_LIST,
    LINE_ENDING_LIST,
    PARITY_LIST,
    STOP_BITS_LIST,
    TIMEOUT_LIST,
)
from .hex_view import bytes_to_hex
from .macro_dialog import MacroDialog
from .macros import (
    MACRO_SLOT_COUNT,
    expand_sequence,
    normalize_macros,
    normalize_sequence,
    parse_macro_script,
)
from .sequence_dialog import SequenceDialog
from .serial_ports import available_ports, display_name, port_details_by_device
from .serial_worker import SerialReader
from .session_log import SessionLog
from .settings_dialog import PreferencesDialog
from .settings_store import SettingsStore
from .theme import (
    apply_windows_titlebar_theme,
    detect_ui_font,
    load_stylesheet,
    resolve_theme,
)
from .translations import Translator
from .ui_loader import load_ui_class

try:  # pragma: no cover - import guard
    from serial import PARITY_EVEN, PARITY_MARK, PARITY_NONE, PARITY_ODD, PARITY_SPACE, Serial
    from serial import SerialException
except ImportError:  # pragma: no cover
    Serial = None  # type: ignore[assignment]
    SerialException = Exception  # type: ignore[assignment]
    PARITY_NONE = PARITY_EVEN = PARITY_ODD = PARITY_MARK = PARITY_SPACE = "N"

_PARITY_MAP = {
    "None": PARITY_NONE,
    "Even": PARITY_EVEN,
    "Odd": PARITY_ODD,
    "Mark": PARITY_MARK,
    "Space": PARITY_SPACE,
}

_FLOW_MAP = {
    "None": {"xonxoff": False, "rtscts": False, "dsrdtr": False},
    "Xon/Xoff": {"xonxoff": True, "rtscts": False, "dsrdtr": False},
    "RTS/CTS": {"xonxoff": False, "rtscts": True, "dsrdtr": False},
    "DSR/DTR": {"xonxoff": False, "rtscts": False, "dsrdtr": True},
}

_LINE_ENDINGS = {"None": b"", "LF": b"\n", "CR": b"\r", "CRLF": b"\r\n"}

_NO_PORT_TEXT = "— no ports found —"


class MainWindow(QMainWindow):
    """Application main window."""

    def __init__(self, settings: SettingsStore) -> None:
        super().__init__()
        self.settings = settings
        self.translator = Translator(settings.get("language", "en"))
        self.current_file: str | None = None

        ui_class = load_ui_class("main_window", "Ui_main_window")
        self.ui = ui_class()
        self.ui.setupUi(self)

        self._serial = None
        self._worker: SerialReader | None = None
        self._thread: QThread | None = None
        self._connected = False
        self._rx_bytes = 0
        self._tx_bytes = 0
        self._ansi = AnsiHtmlConverter()
        self._history: list[str] = []
        self._history_index = -1
        self._history_draft = ""
        self._macros: list[dict[str, str]] = normalize_macros(settings.get("macros"))
        self._sequence: list[dict] = normalize_sequence(settings.get("sequence"))
        self._sequence_repeat: bool = bool(settings.get("sequence_repeat", False))
        self._macro_buttons: list[QPushButton] = []
        self._macro_run_token = 0
        self._search_matches: list = []
        self._search_index = 0

        self._build_history_bar()
        self._build_macro_bar()
        self._build_terminal_theme_toggle()
        self._build_hex_view_toggle()
        self._build_search_bar()
        self._populate_combos()
        self._wire_signals()
        self.ui.send_data_text.document().setDocumentMargin(2)
        self._apply_terminal_options()
        self.apply_appearance()
        self.apply_language()
        self.refresh_ports()
        self._set_status("idle")

    # ------------------------------------------------------------------
    # Setup helpers
    # ------------------------------------------------------------------
    def _populate_combos(self) -> None:
        ui = self.ui
        ui.baudrate_comboBox.addItems(BAUDRATE_LIST)
        ui.len_comboBox.addItems(DATA_BITS_LIST)
        ui.parity_comboBox.addItems(PARITY_LIST)
        ui.bit_comboBox.addItems(STOP_BITS_LIST)
        ui.timeout_comboBox.addItems(TIMEOUT_LIST)
        ui.flow_comboBox.addItems(FLOW_CONTROL_LIST)
        ui.lineEnd_comboBox.addItems(LINE_ENDING_LIST)

        self._select(ui.baudrate_comboBox, "115200")
        if self.settings.get("remember_port", True):
            self._select(ui.baudrate_comboBox, str(self.settings.get("last_baud", "115200")))
        self._select(ui.len_comboBox, "8")
        self._select(ui.parity_comboBox, "None")
        self._select(ui.bit_comboBox, "1")
        self._select(ui.timeout_comboBox, "1")
        self._select(ui.flow_comboBox, "None")
        self._select(ui.lineEnd_comboBox, "LF")

    @staticmethod
    def _select(combo, text: str) -> None:
        index = combo.findText(text)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _wire_signals(self) -> None:
        ui = self.ui
        ui.start_button.clicked.connect(self._on_connect_clicked)
        ui.refresh_button.clicked.connect(self.refresh_ports)
        ui.send_button.clicked.connect(self._send_data)
        ui.clearButton.clicked.connect(self._clear_terminal)
        ui.donateButton.clicked.connect(lambda: webbrowser.open(APP_DONATE_URL))
        ui.send_data_text.installEventFilter(self)
        ui.send_data_text.textChanged.connect(self._update_history_bar)

        ui.actionNew.triggered.connect(lambda: actions.new_terminal(self))
        ui.actionSave.triggered.connect(lambda: actions.save_terminal(self))
        ui.actionSave_As.triggered.connect(lambda: actions.save_terminal_as(self))
        ui.actionExit.triggered.connect(self.close)
        ui.actionCopy.triggered.connect(ui.data_textEdit.copy)
        ui.actionSelect_All.triggered.connect(ui.data_textEdit.selectAll)
        ui.actionClear_Screen.triggered.connect(self._clear_terminal)
        ui.actionClear_Cache.triggered.connect(self._clear_buffers)
        ui.actionReset_terminal.triggered.connect(self._reset_terminal)
        ui.actionBasic_View.triggered.connect(lambda: actions.set_advanced_view(self, False))
        ui.actionAdvanced_View.triggered.connect(lambda: actions.set_advanced_view(self, True))
        ui.actionPreferences.triggered.connect(self._open_preferences)
        ui.actionHelp_2.triggered.connect(lambda: actions.show_help(self))
        ui.actionAbout.triggered.connect(lambda: actions.show_about(self))
        ui.actionLegal.triggered.connect(lambda: actions.show_legal(self))
        ui.actionCheck_for_updates.triggered.connect(lambda: actions.check_for_updates(self))

        search_shortcut = QShortcut(QKeySequence.StandardKey.Find, self)
        search_shortcut.activated.connect(self._open_search_bar)
        self._find_shortcut = search_shortcut

    # ------------------------------------------------------------------
    # Appearance / language
    # ------------------------------------------------------------------
    def _effective_terminal_theme(self) -> str:
        override = self.settings.get("terminal_theme", "auto")
        if override in {"dark", "light"}:
            return override
        return resolve_theme(self.settings.get("theme", DEFAULT_THEME))

    def _build_terminal_theme_toggle(self) -> None:
        self._terminal_theme_btn = QPushButton(self)
        self._terminal_theme_btn.setObjectName("terminalThemeToggle")
        self._terminal_theme_btn.setCheckable(True)
        self._terminal_theme_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._terminal_theme_btn.clicked.connect(self._toggle_terminal_theme)
        self.ui.terminalHeaderLayout.insertWidget(
            self.ui.terminalHeaderLayout.count() - 1, self._terminal_theme_btn
        )

    def _toggle_terminal_theme(self) -> None:
        current = self._effective_terminal_theme()
        next_theme = "light" if current == "dark" else "dark"
        self.settings.set("terminal_theme", next_theme)
        self.settings.save()
        self.apply_appearance()

    def _build_hex_view_toggle(self) -> None:
        self._hex_view_btn = QPushButton(self)
        self._hex_view_btn.setObjectName("hexViewToggle")
        self._hex_view_btn.setCheckable(True)
        self._hex_view_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._hex_view_btn.setChecked(bool(self.settings.get("hex_view", False)))
        self._hex_view_btn.clicked.connect(self._toggle_hex_view)
        self.ui.terminalHeaderLayout.insertWidget(
            self.ui.terminalHeaderLayout.count() - 1, self._hex_view_btn
        )

    def _toggle_hex_view(self) -> None:
        enabled = self._hex_view_btn.isChecked()
        self.settings.set("hex_view", enabled)
        self.settings.save()

    def apply_appearance(self) -> None:
        """(Re)apply the Adwaita theme and the terminal font from settings."""
        theme = self.settings.get("theme", DEFAULT_THEME)
        terminal_theme = self._effective_terminal_theme()
        terminal_font = self.settings.get("font_family", DEFAULT_FONT_FAMILY)
        terminal_size = int(self.settings.get("font_size", DEFAULT_FONT_SIZE))

        ui_font = detect_ui_font()
        stylesheet = load_stylesheet(
            theme=theme,
            font_family=ui_font,
            font_size=9.0,
            terminal_font=terminal_font,
            terminal_size=terminal_size,
            terminal_theme=terminal_theme,
        )

        app = QApplication.instance()
        if app is not None:
            ui_font_obj = QFont(ui_font)
            ui_font_obj.setPointSizeF(9.0)
            app.setFont(ui_font_obj)
            app.setStyleSheet(stylesheet)

        if hasattr(self, "_terminal_theme_btn"):
            is_dark_term = terminal_theme == "dark"
            self._terminal_theme_btn.setChecked(is_dark_term)
            self._terminal_theme_btn.setText("☾" if is_dark_term else "☀")
            self._terminal_theme_btn.setToolTip(self.translator.tr("terminal.theme_tooltip"))
        if hasattr(self, "_hex_view_btn"):
            self._hex_view_btn.setToolTip(self.translator.tr("terminal.hex_tooltip"))

        document = self.ui.data_textEdit.document()
        document.setDefaultFont(QFont(terminal_font, terminal_size))
        self._apply_terminal_options()

        apply_windows_titlebar_theme(self, resolve_theme(theme) == "dark")

    def _apply_terminal_options(self) -> None:
        edit = self.ui.data_textEdit
        max_lines = max(100, int(self.settings.get("max_lines", 5000)))
        edit.document().setMaximumBlockCount(max_lines)
        wrap = (
            QTextEdit.LineWrapMode.WidgetWidth
            if self.settings.get("line_wrap", True)
            else QTextEdit.LineWrapMode.NoWrap
        )
        edit.setLineWrapMode(wrap)

    def apply_language(self) -> None:
        """Retranslate all user-visible strings for the active language."""
        tr = self.translator.tr
        ui = self.ui

        ui.menuFile.setTitle(tr("menu.file"))
        ui.menuEdit.setTitle(tr("menu.edit"))
        ui.menuSetup.setTitle(tr("menu.settings"))
        ui.menuControl.setTitle(tr("menu.connection"))
        ui.menuWindow.setTitle(tr("menu.view"))
        ui.menuHelp.setTitle(tr("menu.help"))

        ui.actionNew.setText(tr("action.new"))
        ui.actionSave.setText(tr("action.save"))
        ui.actionSave_As.setText(tr("action.save_as"))
        ui.actionExit.setText(tr("action.exit"))
        ui.actionCopy.setText(tr("action.copy"))
        ui.actionSelect_All.setText(tr("action.select_all"))
        ui.actionClear_Screen.setText(tr("action.clear_screen"))
        ui.actionClear_Cache.setText(tr("action.clear_buffer"))
        ui.actionReset_terminal.setText(tr("action.reset_terminal"))
        ui.actionPreferences.setText(tr("action.preferences"))
        ui.actionBasic_View.setText(tr("action.basic_view"))
        ui.actionAdvanced_View.setText(tr("action.advanced_view"))
        ui.actionHelp_2.setText(tr("action.help"))
        ui.actionAbout.setText(tr("action.about"))
        ui.actionLegal.setText(tr("action.legal"))
        ui.actionCheck_for_updates.setText(tr("action.check_updates"))

        ui.connectionGroup.setTitle(tr("group.connection"))
        ui.infoGroup.setTitle(tr("group.device"))
        ui.refresh_button.setText("⟳  " + tr("button.scan"))
        ui.label_22.setText(tr("label.port"))
        ui.label_25.setText(tr("label.baud"))
        ui.label_26.setText(tr("label.databits"))
        ui.label_28.setText(tr("label.parity"))
        ui.label_29.setText(tr("label.stopbits"))
        ui.label_30.setText(tr("label.flow"))
        ui.label_27.setText(tr("label.timeout"))
        ui.label.setText(tr("label.lineending"))
        ui.terminalTitleLabel.setText(tr("label.terminal"))
        ui.send_button.setText(tr("button.send"))
        ui.donateButton.setText(tr("button.support"))
        ui.indicate_button.setToolTip("TX activity indicator")
        self._refresh_macro_bar()
        ui.start_button.setText(
            tr("button.disconnect") if self._connected else tr("button.connect")
        )
        ui.data_textEdit.setPlaceholderText(tr("terminal.placeholder"))
        ui.send_data_text.setPlaceholderText(tr("send.placeholder"))
        if hasattr(self, "_terminal_theme_btn"):
            self._terminal_theme_btn.setToolTip(tr("terminal.theme_tooltip"))
        if hasattr(self, "_hex_view_btn"):
            self._hex_view_btn.setText(tr("terminal.hex_label"))
            self._hex_view_btn.setToolTip(tr("terminal.hex_tooltip"))
        if hasattr(self, "_search_edit"):
            self._refresh_search_labels()

        self._set_status("connected" if self._connected else "idle")

    # ------------------------------------------------------------------
    # Ports
    # ------------------------------------------------------------------
    def refresh_ports(self) -> None:
        combo = self.ui.port_comboBox
        previous = combo.currentData()
        if not previous and self.settings.get("remember_port", True):
            previous = self.settings.get("last_port") or None
        combo.clear()
        ports = available_ports()
        if ports:
            for info in ports:
                combo.addItem(display_name(info.device), info.device)
                combo.setItemData(
                    combo.count() - 1, info.detail_text(), Qt.ItemDataRole.ToolTipRole
                )
            if isinstance(previous, str):
                index = combo.findData(previous)
                if index >= 0:
                    combo.setCurrentIndex(index)
        else:
            combo.addItem(_NO_PORT_TEXT, None)

    # ------------------------------------------------------------------
    # Connection lifecycle
    # ------------------------------------------------------------------
    def _on_connect_clicked(self) -> None:
        if self._connected:
            self._disconnect()
            return

        port = self.ui.port_comboBox.currentData() or self.ui.port_comboBox.currentText().strip()
        if not port or port == _NO_PORT_TEXT:
            QMessageBox.warning(self, "No port", "Please select a serial port first.")
            return

        try:
            self._open_serial(port)
        except Exception as exc:
            QMessageBox.critical(
                self, "Connection failed", f"Could not open {port}:\n{exc}"
            )
            return

        if self.settings.get("remember_port", True):
            self.settings.set("last_port", port)
            self.settings.set("last_baud", self.ui.baudrate_comboBox.currentText())
            self.settings.save()
        self._start_worker(port)

    def _open_serial(self, port: str) -> None:
        ui = self.ui
        details = port_details_by_device(port)
        flow = _FLOW_MAP.get(ui.flow_comboBox.currentText(), _FLOW_MAP["None"])
        self._serial = Serial(
            port=port,
            baudrate=int(ui.baudrate_comboBox.currentText()),
            bytesize=int(ui.len_comboBox.currentText()),
            parity=_PARITY_MAP.get(ui.parity_comboBox.currentText(), PARITY_NONE),
            stopbits=float(ui.bit_comboBox.currentText()),
            timeout=float(ui.timeout_comboBox.currentText()),
            xonxoff=flow["xonxoff"],
            rtscts=flow["rtscts"],
            dsrdtr=flow["dsrdtr"],
        )
        if not self._serial.is_open:
            self._serial.open()

        if details is not None:
            ui.options_textEdit.setPlainText(details.detail_text())
        else:
            ui.options_textEdit.setPlainText(f"Port: {port}")

    def _start_worker(self, port: str) -> None:
        self._thread = QThread(self)
        encoding = str(self.settings.get("encoding", "utf-8"))
        log, log_error = None, None
        if self.settings.get("log_to_file", False):
            try:
                log = SessionLog(str(self.settings.get("log_file", "")))
            except (OSError, ValueError) as exc:
                log_error = str(exc)
        self._worker = SerialReader(self._serial, encoding=encoding, log=log)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.data_received.connect(self._on_data_received)
        self._worker.error_occurred.connect(self._on_serial_error)
        self._worker.log_failed.connect(self._on_log_failed)
        self._worker.finished.connect(self._thread.quit)
        self._worker.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

        self._connected = True
        self._set_config_enabled(False)
        self._set_status("connected")
        self.ui.start_button.setText(self.translator.tr("button.disconnect"))
        if log_error is not None:
            self._on_log_failed(log_error)

    def _disconnect(self) -> None:
        # Mark as disconnected first so a late read error during shutdown is
        # ignored by the error handler.
        self._connected = False
        worker, thread = self._worker, self._thread
        self._worker = None
        self._thread = None

        if worker is not None:
            worker.stop()

        # Close the port before waiting so a blocked read returns promptly.
        if self._serial is not None:
            try:
                if self._serial.is_open:
                    self._serial.close()
            except Exception:
                pass
        self._serial = None

        if thread is not None:
            thread.quit()
            thread.wait(2000)

        self._set_config_enabled(True)
        self._set_status("disconnected")
        self.ui.start_button.setText(self.translator.tr("button.connect"))
        self.ui.options_textEdit.setPlainText("Disconnected.")
        self._ansi.reset()

    def _on_serial_error(self, message: str) -> None:
        if not self._connected:
            # Error raised while we were deliberately tearing the port down.
            return
        QMessageBox.warning(
            self,
            "Serial port error",
            "The serial port reported an error and the connection was closed:\n"
            f"{message}",
        )
        self._disconnect()

    def _on_log_failed(self, message: str) -> None:
        QMessageBox.warning(
            self,
            "Log file error",
            "Received data is not being saved to the log file. "
            f"The terminal keeps working.\n{message}",
        )

    def _set_config_enabled(self, enabled: bool) -> None:
        for name in (
            "port_comboBox",
            "baudrate_comboBox",
            "len_comboBox",
            "parity_comboBox",
            "bit_comboBox",
            "flow_comboBox",
            "timeout_comboBox",
            "lineEnd_comboBox",
            "refresh_button",
        ):
            getattr(self.ui, name).setEnabled(enabled)

    # ------------------------------------------------------------------
    # Data
    # ------------------------------------------------------------------
    def _on_data_received(self, text: str) -> None:
        encoding = str(self.settings.get("encoding", "utf-8"))
        raw = text.encode(encoding, errors="replace")
        self._rx_bytes += len(raw)
        if self.settings.get("timestamps", False):
            text = self._prefix_timestamps(text)

        edit = self.ui.data_textEdit
        cursor = edit.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        edit.setTextCursor(cursor)
        if self._hex_view_btn.isChecked():
            edit.insertHtml(f"{bytes_to_hex(raw)}<br>")
        else:
            edit.insertHtml(self._ansi.convert(text))
        if self.settings.get("auto_scroll", True):
            edit.verticalScrollBar().setValue(edit.verticalScrollBar().maximum())
        self._update_counters()

    def _prefix_timestamps(self, text: str) -> str:
        from datetime import datetime

        now = datetime.now()
        if self.settings.get("timestamp_format", "ms") == "sec":
            stamp = now.strftime("%H:%M:%S")
        else:
            stamp = now.strftime("%H:%M:%S.%f")[:-3]
        lines = text.split("\n")
        prefixed = [lines[0]] + [f"[{stamp}] {line}" for line in lines[1:]]
        return "\n".join(prefixed)

    def _write_serial(self, text: str) -> bool:
        if not self._connected or self._serial is None:
            return False
        encoding = str(self.settings.get("encoding", "utf-8"))
        ending = _LINE_ENDINGS.get(self.ui.lineEnd_comboBox.currentText(), b"")
        payload = text.encode(encoding, errors="replace") + ending
        if not payload:
            return True
        try:
            self._serial.write(payload)
            self._serial.flush()
        except Exception as exc:
            QMessageBox.warning(self, "Send failed", f"Could not send data:\n{exc}")
            return False

        self._tx_bytes += len(payload)
        self._update_counters()
        self._blink_indicator()
        if self.settings.get("local_echo", False):
            self._echo_sent(text)
        return True

    def _echo_sent(self, text: str) -> None:
        from html import escape

        edit = self.ui.data_textEdit
        cursor = edit.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        edit.setTextCursor(cursor)
        safe = escape(text).replace("\n", "<br>")
        edit.insertHtml(f'<span style="color:#61afef;">&gt;&gt; {safe}</span><br>')
        if self.settings.get("auto_scroll", True):
            edit.verticalScrollBar().setValue(edit.verticalScrollBar().maximum())

    def _send_data(self) -> None:
        if not self._connected or self._serial is None:
            QMessageBox.information(
                self, "Not connected", "Connect to a serial port before sending data."
            )
            return

        text = self.ui.send_data_text.toPlainText()
        if not self._write_serial(text):
            return

        if text:
            if text in self._history:
                self._history.remove(text)
            self._history.append(text)
            if len(self._history) > 50:
                self._history = self._history[-50:]
        self._history_index = -1
        self._history_draft = ""
        self.ui.send_data_text.clear()
        self._update_history_bar()

    def _blink_indicator(self) -> None:
        self.ui.indicate_button.setChecked(True)
        QTimer.singleShot(250, lambda: self.ui.indicate_button.setChecked(False))

    def _update_counters(self) -> None:
        self.ui.rxCountLabel.setText(f"RX {self._human_bytes(self._rx_bytes)}")
        self.ui.txCountLabel.setText(f"TX {self._human_bytes(self._tx_bytes)}")

    @staticmethod
    def _human_bytes(count: int) -> str:
        if count < 1024:
            return f"{count} B"
        if count < 1024 * 1024:
            return f"{count / 1024:.1f} KB"
        return f"{count / (1024 * 1024):.1f} MB"

    # ------------------------------------------------------------------
    # Terminal search
    # ------------------------------------------------------------------
    def _build_search_bar(self) -> None:
        bar = QWidget(self)
        bar.setObjectName("terminalSearchBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        self._search_edit = QLineEdit(bar)
        self._search_edit.setObjectName("terminalSearchEdit")
        self._search_edit.setClearButtonEnabled(True)
        self._search_edit.installEventFilter(self)
        self._search_edit.textChanged.connect(self._update_search)
        layout.addWidget(self._search_edit, 1)

        self._search_count = QLabel(bar)
        self._search_count.setObjectName("terminalSearchCount")
        layout.addWidget(self._search_count)

        self._search_prev_btn = QPushButton("↑", bar)
        self._search_prev_btn.setObjectName("terminalSearchButton")
        self._search_prev_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._search_prev_btn.clicked.connect(lambda: self._find_match(-1))
        layout.addWidget(self._search_prev_btn)

        self._search_next_btn = QPushButton("↓", bar)
        self._search_next_btn.setObjectName("terminalSearchButton")
        self._search_next_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._search_next_btn.clicked.connect(lambda: self._find_match(1))
        layout.addWidget(self._search_next_btn)

        self._search_close_btn = QPushButton("✕", bar)
        self._search_close_btn.setObjectName("terminalSearchButton")
        self._search_close_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._search_close_btn.clicked.connect(self._close_search_bar)
        layout.addWidget(self._search_close_btn)

        self._search_bar = bar
        self._search_bar.setVisible(False)
        self.ui.terminalLayout.insertWidget(1, bar)
        self._refresh_search_labels()

    def _refresh_search_labels(self) -> None:
        tr = self.translator.tr
        self._search_edit.setPlaceholderText(tr("terminal.search_placeholder"))
        self._search_prev_btn.setToolTip(tr("terminal.search_prev"))
        self._search_next_btn.setToolTip(tr("terminal.search_next"))
        self._search_close_btn.setToolTip(tr("terminal.search_close"))

    def _open_search_bar(self) -> None:
        self._search_bar.setVisible(True)
        self._search_edit.setFocus()
        self._search_edit.selectAll()
        self._update_search()

    def _close_search_bar(self) -> None:
        self._search_bar.setVisible(False)
        self._search_matches = []
        self._search_index = 0
        edit = self.ui.data_textEdit
        cursor = edit.textCursor()
        cursor.clearSelection()
        edit.setTextCursor(cursor)
        edit.setFocus()

    def _update_search(self) -> None:
        query = self._search_edit.text()
        matches = []
        if query:
            document = self.ui.data_textEdit.document()
            cursor = document.find(query)
            while not cursor.isNull():
                matches.append(cursor)
                cursor = document.find(query, cursor.selectionEnd())
        self._search_matches = matches
        self._search_index = 0
        self._select_search_match()

    def _reset_search_matches(self) -> None:
        if self._search_bar.isVisible():
            self._update_search()

    def _find_match(self, direction: int) -> None:
        if not self._search_matches:
            return
        self._search_index = (self._search_index + direction) % len(self._search_matches)
        self._select_search_match()

    def _select_search_match(self) -> None:
        total = len(self._search_matches)
        if not total:
            self._search_count.setText("0/0" if self._search_edit.text() else "")
            return
        self._search_count.setText(f"{self._search_index + 1}/{total}")
        edit = self.ui.data_textEdit
        edit.setTextCursor(self._search_matches[self._search_index])
        edit.ensureCursorVisible()

    # ------------------------------------------------------------------
    # Terminal actions
    # ------------------------------------------------------------------
    def _clear_terminal(self) -> None:
        self.ui.data_textEdit.clear()
        self._ansi.reset()
        self._reset_search_matches()

    def _clear_buffers(self) -> None:
        self.ui.data_textEdit.clear()
        self.ui.send_data_text.clear()
        self._ansi.reset()
        self._reset_search_matches()

    def _reset_terminal(self) -> None:
        self.ui.data_textEdit.clear()
        self.ui.send_data_text.clear()
        self._ansi.reset()
        self.reset_counters()
        self._reset_search_matches()

    def reset_counters(self) -> None:
        self._rx_bytes = 0
        self._tx_bytes = 0
        self._ansi = AnsiHtmlConverter()
        self._update_counters()

    # ------------------------------------------------------------------
    # Preferences
    # ------------------------------------------------------------------
    def _open_preferences(self) -> None:
        dialog = PreferencesDialog(self.settings, self)
        if dialog.exec() == dialog.DialogCode.Accepted:
            self.translator.set_language(self.settings.get("language", "en"))
            self.apply_appearance()
            self.apply_language()

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------
    def _set_status(self, state: str) -> None:
        labels = {
            "connected": self.translator.tr("status.connected"),
            "disconnected": self.translator.tr("status.disconnected"),
            "idle": self.translator.tr("status.idle"),
        }
        self.ui.status_label.setText(labels.get(state, labels["idle"]))
        self._set_dynamic_property(self.ui.status_label, "state", state)
        self._set_dynamic_property(self.ui.statusDot, "state", state)
        self._set_dynamic_property(
            self.ui.start_button, "state", "connected" if self._connected else "idle"
        )

    @staticmethod
    def _set_dynamic_property(widget, name: str, value: str) -> None:
        widget.setProperty(name, value)
        style = widget.style()
        style.unpolish(widget)
        style.polish(widget)
        widget.update()

    # ------------------------------------------------------------------
    # Command history & suggestions
    # ------------------------------------------------------------------
    def _build_history_bar(self) -> None:
        self._history_bar = QWidget(self)
        self._history_bar.setObjectName("historyBar")
        layout = QHBoxLayout(self._history_bar)
        layout.setContentsMargins(0, 2, 0, 0)
        layout.setSpacing(5)
        layout.addStretch()
        self._history_layout = layout
        self._history_bar.setVisible(False)
        self.ui.terminalLayout.addWidget(self._history_bar)

    def _update_history_bar(self) -> None:
        while self._history_layout.count() > 1:
            item = self._history_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

        if not self._history:
            self._history_bar.setVisible(False)
            return

        query = self.ui.send_data_text.toPlainText().strip().lower()
        recent = list(reversed(self._history))
        if query:
            matches = [cmd for cmd in recent if query in cmd.lower()]
            candidates = matches if matches else recent
        else:
            candidates = recent

        for cmd in candidates[:6]:
            label = cmd.replace("\n", " ")
            if len(label) > 28:
                label = label[:27] + "…"
            chip = QPushButton(label, self._history_bar)
            chip.setObjectName("historyChip")
            chip.setToolTip(cmd)
            chip.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            chip.clicked.connect(lambda _checked=False, c=cmd: self._apply_history_text(c))
            self._history_layout.insertWidget(self._history_layout.count() - 1, chip)

        self._history_bar.setVisible(True)

    def _apply_history_text(self, text: str) -> None:
        edit = self.ui.send_data_text
        edit.setPlainText(text)
        cursor = edit.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        edit.setTextCursor(cursor)
        edit.setFocus()

    # ------------------------------------------------------------------
    # Quick Scripts (macros)
    # ------------------------------------------------------------------
    def _build_macro_bar(self) -> None:
        self._macro_bar = QWidget(self)
        self._macro_bar.setObjectName("macroBar")
        layout = QHBoxLayout(self._macro_bar)
        layout.setContentsMargins(0, 2, 0, 0)
        layout.setSpacing(6)

        self._macro_label = QLabel(self.translator.tr("label.scripts"), self._macro_bar)
        self._macro_label.setObjectName("macroLabel")
        layout.addWidget(self._macro_label)

        self._macro_add_btn = QPushButton("+", self._macro_bar)
        self._macro_add_btn.setObjectName("macroAddButton")
        self._macro_add_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._macro_add_btn.setToolTip(self.translator.tr("macro.add_tooltip"))
        self._macro_add_btn.clicked.connect(self._add_macro)
        layout.addWidget(self._macro_add_btn)

        layout.addStretch()

        self._seq_btn = QPushButton(f"▶ {self.translator.tr('seq.button')}", self._macro_bar)
        self._seq_btn.setObjectName("macroFlowButton")
        self._seq_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._seq_btn.setMinimumSize(76, 32)
        self._seq_btn.setToolTip(self.translator.tr("seq.tooltip"))
        self._seq_btn.clicked.connect(self._open_sequence_dialog)
        layout.addWidget(self._seq_btn)

        self._macro_layout = layout
        self._macro_buttons = []
        self.ui.terminalLayout.addWidget(self._macro_bar)
        self._refresh_macro_bar()

    def _refresh_macro_bar(self) -> None:
        if not hasattr(self, "_macro_label"):
            return
        tr = self.translator.tr
        self._macro_label.setText(tr("label.scripts"))
        self._macro_add_btn.setToolTip(tr("macro.add_tooltip"))
        if hasattr(self, "_seq_btn"):
            self._seq_btn.setText(f"▶ {tr('seq.button')}")
            self._seq_btn.setToolTip(tr("seq.tooltip"))

        for btn in self._macro_buttons:
            self._macro_layout.removeWidget(btn)
            btn.setParent(None)
            btn.deleteLater()
        self._macro_buttons = []

        for idx, slot in enumerate(self._macros):
            btn = QPushButton(self._macro_bar)
            btn.setObjectName("macroChip")
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            btn.clicked.connect(lambda _checked=False, i=idx: self._on_macro_clicked(i))
            if idx < MACRO_SLOT_COUNT:
                shortcut = QShortcut(QKeySequence(f"Ctrl+{idx + 1}"), btn)
                shortcut.setAutoRepeat(False)
                shortcut.activated.connect(btn.click)
            btn.customContextMenuRequested.connect(
                lambda pos, i=idx, b=btn: self._show_macro_menu(i, b.mapToGlobal(pos))
            )
            script = slot["script"].strip()
            is_empty = not script
            btn.setText(slot["name"])
            tooltip = tr("macro.empty_tooltip") if is_empty else slot["script"]
            if idx < MACRO_SLOT_COUNT:
                tooltip = f"{tooltip} (Ctrl+{idx + 1})"
            btn.setToolTip(tooltip)
            self._set_dynamic_property(btn, "empty", "true" if is_empty else "false")
            self._macro_layout.insertWidget(1 + idx, btn)
            self._macro_buttons.append(btn)

    def _add_macro(self) -> None:
        index = len(self._macros)
        self._macros.append({"name": f"Script {index + 1}", "script": ""})
        self._save_macros()
        self._edit_macro(index)

    def _on_macro_clicked(self, index: int) -> None:
        if not self._macros[index]["script"].strip():
            self._edit_macro(index)
            return
        self._run_macro(index)

    def _show_macro_menu(self, index: int, global_pos) -> None:
        tr = self.translator.tr
        menu = QMenu(self)
        has_script = bool(self._macros[index]["script"].strip())

        run_action = menu.addAction(tr("macro.run"))
        run_action.setEnabled(has_script)
        edit_action = menu.addAction(tr("macro.edit"))
        clear_action = menu.addAction(tr("macro.clear"))
        clear_action.setEnabled(has_script)
        delete_action = menu.addAction(tr("macro.delete")) if len(self._macros) > 1 else None

        chosen = menu.exec(global_pos)
        if chosen is run_action:
            self._run_macro(index)
        elif chosen is edit_action:
            self._edit_macro(index)
        elif chosen is clear_action:
            self._macros[index] = {"name": f"Script {index + 1}", "script": ""}
            self._save_macros()
        elif delete_action is not None and chosen is delete_action:
            del self._macros[index]
            self._save_macros()

    def _edit_macro(self, index: int) -> None:
        slot = self._macros[index]
        dialog = MacroDialog(
            slot_index=index,
            name=slot["name"],
            script=slot["script"],
            translator=self.translator,
            theme=self.settings.get("theme", DEFAULT_THEME),
            parent=self,
        )
        if dialog.exec():
            name, script = dialog.values()
            self._macros[index] = {"name": name, "script": script}
            self._save_macros()

    def _save_macros(self) -> None:
        self.settings.set("macros", self._macros)
        self.settings.save()
        self._refresh_macro_bar()

    def _open_sequence_dialog(self) -> None:
        dialog = SequenceDialog(
            macros=self._macros,
            sequence=self._sequence,
            repeat=self._sequence_repeat,
            translator=self.translator,
            on_save=self._save_sequence,
            on_run=self._run_sequence,
            on_stop=self._stop_sequence,
            theme=self.settings.get("theme", DEFAULT_THEME),
            parent=self,
        )
        dialog.exec()

    def _save_sequence(self, sequence: list[dict], repeat: bool, macros: list[dict]) -> None:
        if macros != self._macros:
            self._macros = macros
            self.settings.set("macros", self._macros)
            self._refresh_macro_bar()
        self._sequence = normalize_sequence(sequence)
        self._sequence_repeat = bool(repeat)
        self.settings.set("sequence", self._sequence)
        self.settings.set("sequence_repeat", self._sequence_repeat)
        self.settings.save()

    def _stop_sequence(self) -> None:
        self._macro_run_token += 1

    def _run_sequence(self, sequence: list[dict], repeat: bool) -> None:
        if not self._connected or self._serial is None:
            QMessageBox.information(
                self, "Not connected", self.translator.tr("macro.not_connected")
            )
            return
        steps = expand_sequence(sequence, self._macros)
        if not steps:
            return
        self._macro_run_token += 1
        token = self._macro_run_token
        self._execute_macro_steps(steps, 0, token, repeat=repeat)

    def _run_macro(self, index: int) -> None:
        if not self._connected or self._serial is None:
            QMessageBox.information(
                self, "Not connected", self.translator.tr("macro.not_connected")
            )
            return

        steps = parse_macro_script(self._macros[index]["script"])
        if not steps:
            return
        self._macro_run_token += 1
        token = self._macro_run_token
        self._execute_macro_steps(steps, 0, token)

    def _execute_macro_steps(
        self, steps: list, pos: int, token: int, repeat: bool = False
    ) -> None:
        if token != self._macro_run_token or not self._connected or self._serial is None:
            return
        if pos >= len(steps):
            if repeat and steps:
                QTimer.singleShot(
                    50, lambda: self._execute_macro_steps(steps, 0, token, repeat=True)
                )
            return

        kind, value = steps[pos]
        if kind == "delay":
            QTimer.singleShot(
                int(value),
                lambda: self._execute_macro_steps(steps, pos + 1, token, repeat=repeat),
            )
            return
        if kind == "clear":
            self._clear_terminal()
            self._execute_macro_steps(steps, pos + 1, token, repeat=repeat)
            return

        if not self._write_serial(str(value)):
            return
        self._execute_macro_steps(steps, pos + 1, token, repeat=repeat)

    def _navigate_history(self, direction: int) -> bool:
        if not self._history:
            return False
        if direction < 0:  # Up
            if self._history_index == -1:
                self._history_draft = self.ui.send_data_text.toPlainText()
                self._history_index = len(self._history) - 1
            elif self._history_index > 0:
                self._history_index -= 1
            self._apply_history_text(self._history[self._history_index])
            return True
        if self._history_index == -1:
            return False
        if self._history_index < len(self._history) - 1:
            self._history_index += 1
            self._apply_history_text(self._history[self._history_index])
        else:
            self._history_index = -1
            self._apply_history_text(self._history_draft)
        return True

    # ------------------------------------------------------------------
    # Qt overrides
    # ------------------------------------------------------------------
    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (Qt naming)
        if hasattr(self, "_search_edit") and obj is self._search_edit:
            if event.type() == QEvent.Type.KeyPress:
                key = event.key()
                if key == Qt.Key.Key_Escape:
                    self._close_search_bar()
                    return True
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    direction = -1 if event.modifiers() & Qt.KeyboardModifier.ShiftModifier else 1
                    self._find_match(direction)
                    return True
        if obj is self.ui.send_data_text and event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self._send_data()
                return True
            if key == Qt.Key.Key_Up and self._navigate_history(-1):
                return True
            if key == Qt.Key.Key_Down and self._navigate_history(1):
                return True
        return super().eventFilter(obj, event)

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        if event.key() == Qt.Key.Key_Escape and self._search_bar.isVisible():
            self._close_search_bar()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        if self._connected:
            self._disconnect()
        super().closeEvent(event)
