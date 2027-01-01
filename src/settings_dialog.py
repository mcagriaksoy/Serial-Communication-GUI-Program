# -*- coding: utf-8 -*-
"""Preferences dialog for appearance, terminal, connection, and logging options."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFontComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from .constants import DEFAULT_FONT_FAMILY, DEFAULT_FONT_SIZE, DEFAULT_SETTINGS, DEFAULT_THEME
from .settings_store import SettingsStore
from .theme import apply_windows_titlebar_theme, resolve_theme

_THEMES = ["system", "dark", "light"]
_TERMINAL_THEMES = ["auto", "dark", "light"]
_LANGUAGES = ["en", "tr"]
_ENCODINGS = ["utf-8", "ascii", "latin-1"]
_TS_FORMATS = ["ms", "sec"]


class PreferencesDialog(QDialog):
    """Edit application preferences and persist them on save."""

    def __init__(self, settings: SettingsStore, parent=None) -> None:
        super().__init__(parent)
        self._settings = settings
        self.setWindowTitle("Preferences")
        self.setMinimumWidth(420)

        root = QVBoxLayout(self)
        root.setSpacing(10)

        # Appearance & Terminal
        appearance = QGroupBox("Appearance & Terminal", self)
        app_form = QFormLayout(appearance)
        app_form.setSpacing(8)

        self._theme_combo = QComboBox(appearance)
        self._theme_combo.addItems(["System", "Dark", "Light"])

        self._term_theme_combo = QComboBox(appearance)
        self._term_theme_combo.addItems(["Auto (follow app)", "Dark", "Light"])

        self._lang_combo = QComboBox(appearance)
        self._lang_combo.addItems(["English", "Türkçe"])

        self._font_combo = QFontComboBox(appearance)

        self._font_size_spin = QSpinBox(appearance)
        self._font_size_spin.setRange(6, 36)

        self._max_lines_spin = QSpinBox(appearance)
        self._max_lines_spin.setRange(100, 100_000)
        self._max_lines_spin.setSingleStep(500)

        self._auto_scroll_cb = QCheckBox("Auto-scroll on new data", appearance)
        self._line_wrap_cb = QCheckBox("Wrap long lines", appearance)

        app_form.addRow("App theme", self._theme_combo)
        app_form.addRow("Terminal theme", self._term_theme_combo)
        app_form.addRow("Language", self._lang_combo)
        app_form.addRow("Terminal font", self._font_combo)
        app_form.addRow("Font size", self._font_size_spin)
        app_form.addRow("Max lines", self._max_lines_spin)
        app_form.addRow("", self._auto_scroll_cb)
        app_form.addRow("", self._line_wrap_cb)
        root.addWidget(appearance)

        # Connection & Logging
        connection = QGroupBox("Connection & Logging", self)
        conn_form = QFormLayout(connection)
        conn_form.setSpacing(8)

        self._encoding_combo = QComboBox(connection)
        self._encoding_combo.addItems(["UTF-8", "ASCII", "Latin-1"])

        self._remember_port_cb = QCheckBox("Remember last port & baud rate", connection)
        self._auto_reconnect_cb = QCheckBox("Auto-reconnect when port drops", connection)
        self._local_echo_cb = QCheckBox("Local echo (show sent commands)", connection)
        self._timestamps_cb = QCheckBox("Prefix lines with timestamps", connection)

        self._ts_format_combo = QComboBox(connection)
        self._ts_format_combo.addItems(["HH:MM:SS.mmm", "HH:MM:SS"])

        self._log_cb = QCheckBox("Save received data to a file (applies on next connect)", connection)
        self._log_path_edit = QLineEdit(connection)
        self._log_browse_btn = QPushButton("Browse…", connection)
        log_row = QHBoxLayout()
        log_row.addWidget(self._log_path_edit)
        log_row.addWidget(self._log_browse_btn)
        self._log_path_edit.setEnabled(False)
        self._log_browse_btn.setEnabled(False)
        self._log_cb.toggled.connect(self._log_path_edit.setEnabled)
        self._log_cb.toggled.connect(self._log_browse_btn.setEnabled)
        self._log_browse_btn.clicked.connect(self._browse_log_file)

        conn_form.addRow("Encoding", self._encoding_combo)
        conn_form.addRow("Timestamp format", self._ts_format_combo)
        conn_form.addRow("", self._remember_port_cb)
        conn_form.addRow("", self._auto_reconnect_cb)
        conn_form.addRow("", self._local_echo_cb)
        conn_form.addRow("", self._timestamps_cb)
        conn_form.addRow("", self._log_cb)
        conn_form.addRow("Log file", log_row)
        root.addWidget(connection)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        reset_btn = QPushButton("Restore Defaults", self)
        buttons.addButton(reset_btn, QDialogButtonBox.ButtonRole.ResetRole)

        save_btn = buttons.button(QDialogButtonBox.StandardButton.Save)
        if save_btn is not None:
            save_btn.setObjectName("primaryButton")

        reset_btn.clicked.connect(lambda: self._load_values(DEFAULT_SETTINGS))
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        self._load_values(self._settings.as_dict())
        apply_windows_titlebar_theme(
            self, resolve_theme(self._settings.get("theme", DEFAULT_THEME)) == "dark"
        )

    def _load_values(self, data: dict) -> None:
        theme = data.get("theme", DEFAULT_THEME)
        self._theme_combo.setCurrentIndex(_THEMES.index(theme) if theme in _THEMES else 0)

        term_theme = data.get("terminal_theme", "auto")
        self._term_theme_combo.setCurrentIndex(
            _TERMINAL_THEMES.index(term_theme) if term_theme in _TERMINAL_THEMES else 0
        )

        lang = data.get("language", "en")
        self._lang_combo.setCurrentIndex(_LANGUAGES.index(lang) if lang in _LANGUAGES else 0)

        self._font_combo.setCurrentFont(data.get("font_family", DEFAULT_FONT_FAMILY))
        self._font_size_spin.setValue(int(data.get("font_size", DEFAULT_FONT_SIZE)))
        self._max_lines_spin.setValue(int(data.get("max_lines", 5000)))
        self._auto_scroll_cb.setChecked(bool(data.get("auto_scroll", True)))
        self._line_wrap_cb.setChecked(bool(data.get("line_wrap", True)))

        encoding = data.get("encoding", "utf-8")
        self._encoding_combo.setCurrentIndex(
            _ENCODINGS.index(encoding) if encoding in _ENCODINGS else 0
        )

        ts_fmt = data.get("timestamp_format", "ms")
        self._ts_format_combo.setCurrentIndex(
            _TS_FORMATS.index(ts_fmt) if ts_fmt in _TS_FORMATS else 0
        )

        self._remember_port_cb.setChecked(bool(data.get("remember_port", True)))
        self._auto_reconnect_cb.setChecked(bool(data.get("auto_reconnect", False)))
        self._local_echo_cb.setChecked(bool(data.get("local_echo", False)))
        self._timestamps_cb.setChecked(bool(data.get("timestamps", False)))
        self._log_cb.setChecked(bool(data.get("log_to_file", False)))
        self._log_path_edit.setText(str(data.get("log_file", "")))

    def _browse_log_file(self) -> None:
        # The log is appended to, so an overwrite prompt would be misleading.
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Choose log file",
            self._log_path_edit.text(),
            "Log files (*.log *.txt);;All files (*)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            self._log_path_edit.setText(path)

    def _on_accept(self) -> None:
        log_file = self._log_path_edit.text().strip()
        if self._log_cb.isChecked() and not log_file:
            QMessageBox.warning(self, "Log file", "Choose a file to save received data to.")
            self._log_path_edit.setFocus()
            return
        self._settings.update(
            {
                "theme": _THEMES[self._theme_combo.currentIndex()],
                "terminal_theme": _TERMINAL_THEMES[self._term_theme_combo.currentIndex()],
                "language": _LANGUAGES[self._lang_combo.currentIndex()],
                "font_family": self._font_combo.currentFont().family(),
                "font_size": self._font_size_spin.value(),
                "max_lines": self._max_lines_spin.value(),
                "auto_scroll": self._auto_scroll_cb.isChecked(),
                "line_wrap": self._line_wrap_cb.isChecked(),
                "encoding": _ENCODINGS[self._encoding_combo.currentIndex()],
                "timestamp_format": _TS_FORMATS[self._ts_format_combo.currentIndex()],
                "remember_port": self._remember_port_cb.isChecked(),
                "auto_reconnect": self._auto_reconnect_cb.isChecked(),
                "local_echo": self._local_echo_cb.isChecked(),
                "timestamps": self._timestamps_cb.isChecked(),
                "log_to_file": self._log_cb.isChecked(),
                "log_file": log_file,
            }
        )
        self._settings.save()
        self.accept()
