# -*- coding: utf-8 -*-
"""Drag-and-drop Sequence Builder dialog for chaining Quick Scripts and actions."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from .constants import DEFAULT_THEME
from .macros import MAX_DELAY_MS, load_flow, normalize_sequence, save_flow
from .theme import apply_windows_titlebar_theme, resolve_theme


def _format_step(step: dict[str, Any]) -> str:
    kind = step.get("type")
    if kind == "macro":
        return f"[Script]  {step.get('name', '')}"
    if kind == "delay":
        return f"[Delay]   {step.get('ms', 500)} ms"
    if kind == "send":
        preview = str(step.get("text", "")).replace("\n", " ")
        if len(preview) > 32:
            preview = preview[:31] + "…"
        return f"[Send]    {preview}"
    if kind == "clear":
        return "[Action]  Clear terminal"
    return str(step)


class SequenceDialog(QDialog):
    """Build, reorder, save, and run a sequence of scripts and built-in actions."""

    def __init__(
        self,
        macros: list[dict[str, str]],
        sequence: list[dict[str, Any]],
        repeat: bool,
        translator,
        on_save: Callable[[list[dict[str, Any]], bool, list[dict[str, str]]], None],
        on_run: Callable[[list[dict[str, Any]], bool], None],
        on_stop: Callable[[], None],
        theme: str = DEFAULT_THEME,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._macros = macros
        self._tr = translator.tr
        self._on_save = on_save
        self._on_run = on_run
        self._on_stop = on_stop

        self.setWindowTitle(self._tr("seq.dialog_title"))
        self.setMinimumSize(620, 400)

        root = QVBoxLayout(self)
        root.setSpacing(10)

        columns = QHBoxLayout()
        columns.setSpacing(10)

        # Left: available blocks palette
        palette_box = QGroupBox(self._tr("seq.available"), self)
        palette_layout = QVBoxLayout(palette_box)
        self._palette = QListWidget(palette_box)
        self._populate_palette()
        self._palette.itemDoubleClicked.connect(self._add_from_palette)
        palette_layout.addWidget(self._palette)

        add_btn = QPushButton(self._tr("seq.add"), palette_box)
        add_btn.clicked.connect(lambda: self._add_from_palette(self._palette.currentItem()))
        palette_layout.addWidget(add_btn)
        columns.addWidget(palette_box, 1)

        # Right: reorderable sequence list
        seq_box = QGroupBox(self._tr("seq.steps"), self)
        seq_layout = QVBoxLayout(seq_box)
        self._seq_list = QListWidget(seq_box)
        self._seq_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self._seq_list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self._seq_list.itemDoubleClicked.connect(self._edit_step_item)
        seq_layout.addWidget(self._seq_list)

        seq_controls = QHBoxLayout()
        remove_btn = QPushButton(self._tr("seq.remove"), seq_box)
        clear_btn = QPushButton(self._tr("seq.clear"), seq_box)
        remove_btn.clicked.connect(self._remove_selected)
        clear_btn.clicked.connect(self._seq_list.clear)
        seq_controls.addWidget(remove_btn)
        seq_controls.addWidget(clear_btn)
        seq_controls.addStretch()
        seq_layout.addLayout(seq_controls)
        columns.addWidget(seq_box, 2)

        root.addLayout(columns)

        # Bottom controls
        bottom = QHBoxLayout()
        self._repeat_cb = QCheckBox(self._tr("seq.repeat"), self)
        self._repeat_cb.setChecked(bool(repeat))
        bottom.addWidget(self._repeat_cb)
        bottom.addStretch()

        self._run_btn = QPushButton(f"▶  {self._tr('seq.run')}", self)
        self._run_btn.setObjectName("primaryButton")
        self._stop_btn = QPushButton(f"■  {self._tr('seq.stop')}", self)
        self._run_btn.clicked.connect(self._handle_run)
        self._stop_btn.clicked.connect(self._on_stop)
        bottom.addWidget(self._run_btn)
        bottom.addWidget(self._stop_btn)
        root.addLayout(bottom)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Close,
            self,
        )
        action = QDialogButtonBox.ButtonRole.ActionRole
        buttons.addButton(self._tr("seq.import"), action).clicked.connect(self._import_json)
        buttons.addButton(self._tr("seq.export"), action).clicked.connect(self._export_json)
        buttons.accepted.connect(self._handle_save)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        for step in normalize_sequence(sequence):
            self._append_step(step)

        apply_windows_titlebar_theme(self, resolve_theme(theme) == "dark")

    def _import_json(self) -> None:
        title = self._tr("seq.import")
        filename, _ = QFileDialog.getOpenFileName(self, title, "", "JSON (*.json)")
        if not filename:
            return
        try:
            macros, sequence, repeat = load_flow(Path(filename))
        except (OSError, ValueError, RecursionError):
            QMessageBox.warning(self, title, self._tr("seq.import_error"))
            return

        self._macros = macros
        self._palette.clear()
        self._populate_palette()
        self._seq_list.clear()
        for step in sequence:
            self._append_step(step)
        self._repeat_cb.setChecked(repeat)

    def _export_json(self) -> None:
        title = self._tr("seq.export")
        filename, _ = QFileDialog.getSaveFileName(self, title, "flow.json", "JSON (*.json)")
        if not filename:
            return
        try:
            save_flow(
                Path(filename), self._macros, self.current_sequence(), self._repeat_cb.isChecked()
            )
        except (OSError, ValueError):
            QMessageBox.warning(self, title, self._tr("seq.export_error"))

    def _populate_palette(self) -> None:
        for slot in self._macros:
            if not slot["script"].strip():
                continue
            item = QListWidgetItem(f"[Script]  {slot['name']}")
            item.setData(Qt.ItemDataRole.UserRole, {"type": "macro", "name": slot["name"]})
            self._palette.addItem(item)

        builtins = [
            ("[Delay]   500 ms", {"type": "delay", "ms": 500}),
            ("[Send]    Custom text…", {"type": "send", "text": ""}),
            ("[Action]  Clear terminal", {"type": "clear"}),
        ]
        for label, payload in builtins:
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, payload)
            self._palette.addItem(item)

    def _append_step(self, step: dict[str, Any]) -> None:
        item = QListWidgetItem(_format_step(step))
        item.setData(Qt.ItemDataRole.UserRole, dict(step))
        self._seq_list.addItem(item)

    def _add_from_palette(self, item: QListWidgetItem | None) -> None:
        if item is None:
            return
        raw = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(raw, dict):
            return
        step = dict(raw)
        if step["type"] == "delay":
            ms, ok = QInputDialog.getInt(
                self, self._tr("seq.delay_title"), self._tr("seq.delay_prompt"), 500, 1, MAX_DELAY_MS
            )
            if not ok:
                return
            step["ms"] = ms
        elif step["type"] == "send":
            text, ok = QInputDialog.getText(
                self, self._tr("seq.send_title"), self._tr("seq.send_prompt")
            )
            if not ok or not text:
                return
            step["text"] = text
        self._append_step(step)

    def _edit_step_item(self, item: QListWidgetItem) -> None:
        step = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(step, dict):
            return
        if step["type"] == "delay":
            ms, ok = QInputDialog.getInt(
                self,
                self._tr("seq.delay_title"),
                self._tr("seq.delay_prompt"),
                int(step.get("ms", 500)),
                1,
                MAX_DELAY_MS,
            )
            if not ok:
                return
            step = {"type": "delay", "ms": ms}
        elif step["type"] == "send":
            text, ok = QInputDialog.getText(
                self,
                self._tr("seq.send_title"),
                self._tr("seq.send_prompt"),
                text=str(step.get("text", "")),
            )
            if not ok or not text:
                return
            step = {"type": "send", "text": text}
        else:
            return
        item.setData(Qt.ItemDataRole.UserRole, step)
        item.setText(_format_step(step))

    def _remove_selected(self) -> None:
        row = self._seq_list.currentRow()
        if row >= 0:
            self._seq_list.takeItem(row)

    def current_sequence(self) -> list[dict[str, Any]]:
        steps = []
        for i in range(self._seq_list.count()):
            data = self._seq_list.item(i).data(Qt.ItemDataRole.UserRole)
            if isinstance(data, dict):
                steps.append(dict(data))
        return normalize_sequence(steps)

    def _handle_save(self) -> None:
        self._on_save(self.current_sequence(), self._repeat_cb.isChecked(), self._macros)
        self.accept()

    def _handle_run(self) -> None:
        seq = self.current_sequence()
        repeat = self._repeat_cb.isChecked()
        self._on_save(seq, repeat, self._macros)
        self._on_run(seq, repeat)
