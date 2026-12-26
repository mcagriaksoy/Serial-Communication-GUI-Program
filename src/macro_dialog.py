# -*- coding: utf-8 -*-
"""Dialog for creating or editing a Quick Script (macro) slot."""

from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from .constants import DEFAULT_FONT_FAMILY, DEFAULT_THEME
from .theme import apply_windows_titlebar_theme, resolve_theme


class MacroDialog(QDialog):
    """Edit the name and multi-line script of a single macro slot."""

    def __init__(
        self,
        slot_index: int,
        name: str,
        script: str,
        translator,
        theme: str = DEFAULT_THEME,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._slot_index = slot_index
        tr = translator.tr

        self.setWindowTitle(f"{tr('macro.dialog_title')} #{slot_index + 1}")
        self.setMinimumSize(420, 280)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(8)

        self._name_edit = QLineEdit(name, self)
        self._name_edit.setMaxLength(24)
        self._name_edit.setPlaceholderText(f"Script {slot_index + 1}")

        self._script_edit = QPlainTextEdit(script, self)
        font = QFont(DEFAULT_FONT_FAMILY)
        font.setStyleHint(QFont.StyleHint.Monospace)
        self._script_edit.setFont(font)
        self._script_edit.setPlaceholderText(tr("macro.placeholder"))

        form.addRow(tr("macro.name"), self._name_edit)
        form.addRow(tr("macro.script"), self._script_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        clear_btn = QPushButton(tr("macro.clear"), self)
        buttons.addButton(clear_btn, QDialogButtonBox.ButtonRole.ResetRole)

        save_btn = buttons.button(QDialogButtonBox.StandardButton.Save)
        if save_btn is not None:
            save_btn.setObjectName("primaryButton")

        clear_btn.clicked.connect(self._on_clear)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        apply_windows_titlebar_theme(self, resolve_theme(theme) == "dark")

    def _on_clear(self) -> None:
        self._script_edit.clear()
        self._name_edit.setText(f"Script {self._slot_index + 1}")

    def values(self) -> tuple[str, str]:
        name = self._name_edit.text().strip() or f"Script {self._slot_index + 1}"
        script = self._script_edit.toPlainText()
        return name, script
