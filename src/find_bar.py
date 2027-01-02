# -*- coding: utf-8 -*-
"""Find bar for searching the text of the terminal."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QPalette, QShortcut, QTextCursor, QTextDocument
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QWidget

from .translations import Translator


class FindBar(QWidget):
    """Search box that jumps between matches in a text edit."""

    def __init__(self, edit: QTextEdit, translator: Translator, parent: QWidget) -> None:
        super().__init__(parent)
        self._edit = edit
        self._translator = translator
        # Kept apart from the edit's own cursor, which moves to the end of the
        # text whenever serial data arrives.
        self._match = QTextCursor()

        self.input = QLineEdit(self)
        self.input.textChanged.connect(self._on_text_changed)
        self.input.returnPressed.connect(self.find_next)
        self._no_results = QLabel(self)
        self._no_results.setVisible(False)
        self._previous_btn = self._add_button("↑", self.find_previous)
        self._next_btn = self._add_button("↓", self.find_next)
        self._close_btn = self._add_button("✕", self.close_bar)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(self.input, 1)
        layout.addWidget(self._no_results)
        layout.addWidget(self._previous_btn)
        layout.addWidget(self._next_btn)
        layout.addWidget(self._close_btn)

        for key in ("Shift+Return", "Shift+Enter"):
            QShortcut(
                QKeySequence(key),
                self.input,
                self.find_previous,
                context=Qt.ShortcutContext.WidgetShortcut,
            )
        QShortcut(QKeySequence("Esc"), self, self.close_bar)

        self.retranslate()
        self.setVisible(False)

    def _add_button(self, text: str, on_click) -> QPushButton:
        button = QPushButton(text, self)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.clicked.connect(lambda _checked=False: on_click())
        return button

    def retranslate(self) -> None:
        tr = self._translator.tr
        self.input.setPlaceholderText(tr("find.placeholder"))
        self._no_results.setText(tr("find.no_results"))
        self._previous_btn.setToolTip(tr("find.previous"))
        self._next_btn.setToolTip(tr("find.next"))
        self._close_btn.setToolTip(tr("find.close"))

    def has_match(self) -> bool:
        """Return whether a match is currently highlighted."""
        return self._match.hasSelection()

    def open_bar(self) -> None:
        self.setVisible(True)
        self.input.setFocus()
        self.input.selectAll()
        if not self.has_match():
            self._on_text_changed()

    def close_bar(self) -> None:
        self.setVisible(False)
        self._set_match(QTextCursor())
        self._edit.setFocus()

    def find_next(self) -> None:
        self._find(self._start_cursor())

    def find_previous(self) -> None:
        self._find(self._start_cursor(), backward=True)

    def _start_cursor(self) -> QTextCursor:
        return self._match if self.has_match() else self._edit.textCursor()

    def _on_text_changed(self) -> None:
        # Search from the start of the current match, so that typing more
        # characters extends it instead of skipping to the next one.
        start = self._start_cursor()
        cursor = QTextCursor(self._edit.document())
        cursor.setPosition(start.selectionStart())
        self._find(cursor)

    def _find(self, start: QTextCursor, backward: bool = False) -> None:
        query = self.input.text()
        document = self._edit.document()
        match = QTextCursor()
        if query:
            flags = QTextDocument.FindFlag(0)
            wrapped = QTextCursor(document)
            if backward:
                flags = QTextDocument.FindFlag.FindBackward
                wrapped.movePosition(QTextCursor.MoveOperation.End)
            match = document.find(query, start, flags)
            if match.isNull():
                match = document.find(query, wrapped, flags)
        self._set_match(match)
        self._no_results.setVisible(bool(query) and match.isNull())

    def _set_match(self, match: QTextCursor) -> None:
        self._match = match
        if match.isNull():
            self._edit.setExtraSelections([])
            return

        self._edit.setTextCursor(match)
        # Text received later must not extend a match at the end of the text.
        match.setKeepPositionOnInsert(True)
        selection = QTextEdit.ExtraSelection()
        selection.cursor = match
        palette = self._edit.palette()
        selection.format.setBackground(palette.brush(QPalette.ColorRole.Highlight))
        selection.format.setForeground(palette.brush(QPalette.ColorRole.HighlightedText))
        self._edit.setExtraSelections([selection])
