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
