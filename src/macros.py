# -*- coding: utf-8 -*-
"""Helpers for Quick Scripts (macros).

This module is intentionally free of Qt imports so script parsing and
normalization can be unit-tested in any headless environment.
"""

from __future__ import annotations

import re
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
