# -*- coding: utf-8 -*-
"""Unit tests for headless-safe helpers in :mod:`src.actions`."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.actions import _extract_latest_version, new_terminal, save_terminal, set_advanced_view


class _FakeTextEdit:
    def __init__(self, text: str = "") -> None:
        self._text = text
        self.cleared = False

    def clear(self) -> None:
        self._text = ""
        self.cleared = True

    def toPlainText(self) -> str:
        return self._text


class _FakeWidget:
    def __init__(self) -> None:
        self.visible: bool | None = None

    def setVisible(self, enabled: bool) -> None:
        self.visible = enabled


def test_new_terminal_clears_text_file_and_counters():
    text_edit = _FakeTextEdit("some output")
    counters_reset = False

    def _reset():
        nonlocal counters_reset
        counters_reset = True

    window = SimpleNamespace(
        ui=SimpleNamespace(data_textEdit=text_edit),
        current_file="/tmp/log.txt",
        reset_counters=_reset,
    )

    new_terminal(window)

    assert text_edit.cleared
    assert window.current_file is None
    assert counters_reset


def test_set_advanced_view_toggles_panel_and_donate_button():
    panel = _FakeWidget()
    donate = _FakeWidget()
    window = SimpleNamespace(
        ui=SimpleNamespace(configPanel=panel, donateButton=donate)
    )

    set_advanced_view(window, False)
    assert panel.visible is False
    assert donate.visible is False

    set_advanced_view(window, True)
    assert panel.visible is True
    assert donate.visible is True


def test_save_terminal_writes_to_existing_file(tmp_path):
    target = tmp_path / "output.txt"
    window = SimpleNamespace(
        ui=SimpleNamespace(data_textEdit=_FakeTextEdit("serial line 1\n")),
        current_file=str(target),
    )

    save_terminal(window)

    assert target.read_text(encoding="utf-8") == "serial line 1\n"


def test_extract_latest_version_validates_and_rejects_bad_payloads():
    assert _extract_latest_version([{"name": "v2.0.0"}]) == "2.0.0"
    assert _extract_latest_version([{"name": "1.9.3-beta.1"}]) == "1.9.3-beta.1"
    assert _extract_latest_version([]) is None
    assert _extract_latest_version("not-a-list") is None
    assert _extract_latest_version(["not-a-dict"]) is None
    assert _extract_latest_version([{"name": "<script>alert(1)</script>"}]) is None
