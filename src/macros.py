# -*- coding: utf-8 -*-
"""Helpers for Quick Scripts (macros).

This module is intentionally free of Qt imports so script parsing and
normalization can be unit-tested in any headless environment.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, List, Tuple

MACRO_SLOT_COUNT = 4
MAX_DELAY_MS = 60_000
_DELAY_RE = re.compile(r"^#delay\s+(\d+)\s*$", re.IGNORECASE)

MacroStep = Tuple[str, Any]  # ("send", str) | ("delay", int)


def parse_macro_script(script: str) -> List[MacroStep]:
    """Parse a multi-line macro script into executable steps.

    - Blank lines are skipped.
    - ``#delay <ms>`` pauses execution for ``<ms>`` milliseconds.
    - Other lines starting with ``#`` are treated as comments and ignored.
    - All other lines are sent verbatim (stripped of trailing CR/LF only).
    """
    steps: List[MacroStep] = []
    if not script:
        return steps

    for raw_line in script.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        delay_match = _DELAY_RE.match(stripped)
        if delay_match:
            ms = min(int(delay_match.group(1)), MAX_DELAY_MS)
            if ms > 0:
                steps.append(("delay", ms))
            continue
        if stripped.startswith("#"):
            continue
        steps.append(("send", raw_line.rstrip("\r\n")))

    return steps


def normalize_macros(raw: Any, min_count: int = MACRO_SLOT_COUNT) -> List[dict[str, str]]:
    """Return a clean list of macro slot dictionaries.

    Preserves all valid user-added slots beyond ``min_count`` and pads with
    empty slots when fewer than ``min_count`` entries exist.
    """
    items: List[dict[str, str]] = []
    source = raw if isinstance(raw, list) else []
    target_count = max(min_count, len(source))

    for index in range(target_count):
        entry = source[index] if index < len(source) and isinstance(source[index], dict) else {}
        name = str(entry.get("name", "")).strip() or f"Script {index + 1}"
        script = str(entry.get("script", ""))
        items.append({"name": name, "script": script})

    return items


def normalize_sequence(raw: Any) -> List[dict[str, Any]]:
    """Return a clean list of sequence step dictionaries."""
    if not isinstance(raw, list):
        return []
    steps: List[dict[str, Any]] = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        kind = entry.get("type")
        if kind == "macro":
            name = str(entry.get("name", "")).strip()
            if name:
                steps.append({"type": "macro", "name": name})
        elif kind == "delay":
            try:
                ms = min(max(1, int(entry.get("ms", 500))), MAX_DELAY_MS)
            except (TypeError, ValueError):
                ms = 500
            steps.append({"type": "delay", "ms": ms})
        elif kind == "send":
            text = str(entry.get("text", ""))
            if text:
                steps.append({"type": "send", "text": text})
        elif kind == "clear":
            steps.append({"type": "clear"})
    return steps


def expand_sequence(
    sequence: List[dict[str, Any]],
    macros: List[dict[str, str]],
) -> List[MacroStep]:
    """Expand a sequence definition into flat executable steps."""
    by_name = {m["name"]: m["script"] for m in macros}
    steps: List[MacroStep] = []
    for entry in sequence:
        kind = entry.get("type")
        if kind == "macro":
            script = by_name.get(entry.get("name", ""), "")
            steps.extend(parse_macro_script(script))
        elif kind == "delay":
            try:
                ms = min(int(entry.get("ms", 0)), MAX_DELAY_MS)
            except (TypeError, ValueError):
                ms = 0
            if ms > 0:
                steps.append(("delay", ms))
        elif kind == "send":
            text = str(entry.get("text", ""))
            if text:
                steps.append(("send", text))
        elif kind == "clear":
            steps.append(("clear", None))
    return steps


def save_flow(path: Path, macros: list[dict], sequence: list[dict], repeat: bool) -> None:
    """Back up only the Quick Scripts and Flow settings."""
    data = {"macros": macros, "sequence": sequence, "sequence_repeat": repeat}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _check_text(value: Any) -> None:
    if not isinstance(value, str):
        raise ValueError("Expected text")
    # JSON escapes can contain lone surrogates that cannot be saved in UTF-8 settings.
    value.encode("utf-8")


def load_flow(path: Path) -> tuple[list[dict[str, str]], list[dict[str, Any]], bool]:
    """Validate the whole backup before replacing any part of the current Flow."""
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("Expected a Flow object")
    macros = data.get("macros")
    steps = data.get("sequence")
    repeat = data.get("sequence_repeat", False)
    if not isinstance(macros, list) or not isinstance(steps, list) or not isinstance(repeat, bool):
        raise ValueError("Invalid Flow settings")

    # Settings recovery is deliberately forgiving. For imports, reject data that
    # would otherwise be silently discarded or converted to a command string.
    for slot in macros:
        if not isinstance(slot, dict):
            raise ValueError("Invalid Quick Script")
        _check_text(slot.get("name"))
        _check_text(slot.get("script"))
    for step in steps:
        if not isinstance(step, dict):
            raise ValueError("Invalid Flow step")
        kind = step.get("type")
        if kind == "delay" and type(step.get("ms")) is not int:
            raise ValueError("Expected an integer delay")
        if kind == "macro":
            _check_text(step.get("name"))
        if kind == "send":
            _check_text(step.get("text"))

    sequence = normalize_sequence(steps)
    if len(sequence) != len(steps):
        raise ValueError("Unknown or incomplete Flow step")
    return normalize_macros(macros), sequence, repeat
