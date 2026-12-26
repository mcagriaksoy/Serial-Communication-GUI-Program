# -*- coding: utf-8 -*-
"""Unit tests for :mod:`src.macros`."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.constants import DEFAULT_MACROS
from src.macros import (
    MACRO_SLOT_COUNT,
    MAX_DELAY_MS,
    expand_sequence,
    normalize_macros,
    normalize_sequence,
    parse_macro_script,
)


def test_parse_macro_script_empty():
    assert parse_macro_script("") == []
    assert parse_macro_script("   \n\n  ") == []


def test_parse_macro_script_commands_delays_and_comments():
    script = """
    # Initialize device
    AT+STATUS?
    #delay 500
    
    #DELAY 250
    AT+RST
    #delay 0
    """
    assert parse_macro_script(script) == [
        ("send", "    AT+STATUS?"),
        ("delay", 500),
        ("delay", 250),
        ("send", "    AT+RST"),
    ]


def test_normalize_macros_handles_missing_and_corrupt_data():
    result = normalize_macros(None)
    assert len(result) == MACRO_SLOT_COUNT
    assert result[0] == {"name": "Script 1", "script": ""}

    corrupt = ["bad", {"name": "  Ping ", "script": "AT"}]
    normalized = normalize_macros(corrupt)
    assert normalized[0] == {"name": "Script 1", "script": ""}
    assert normalized[1] == {"name": "Ping", "script": "AT"}
    assert normalized[2] == {"name": "Script 3", "script": ""}
    assert normalized[3] == {"name": "Script 4", "script": ""}


def test_normalize_macros_returns_fresh_copies():
    result = normalize_macros(DEFAULT_MACROS)
    result[0]["name"] = "Changed"
    assert DEFAULT_MACROS[0]["name"] == "Status"


def test_normalize_macros_preserves_extra_slots():
    extra = DEFAULT_MACROS + [{"name": "Ping", "script": "AT+PING"}]
    result = normalize_macros(extra)
    assert len(result) == len(DEFAULT_MACROS) + 1
    assert result[-1] == {"name": "Ping", "script": "AT+PING"}


def test_parse_macro_script_caps_excessive_delay():
    assert parse_macro_script("#delay 999999999") == [("delay", MAX_DELAY_MS)]


def test_normalize_and_expand_sequence():
    macros = [
        {"name": "Status", "script": "AT+STATUS?"},
        {"name": "Reset", "script": "AT+RST\n#delay 100"},
    ]
    raw = [
        "invalid",
        {"type": "macro", "name": "Status"},
        {"type": "delay", "ms": 99999999},
        {"type": "send", "text": "AT+PING"},
        {"type": "clear"},
        {"type": "macro", "name": "Reset"},
    ]
    seq = normalize_sequence(raw)
    assert len(seq) == 5
    assert seq[1] == {"type": "delay", "ms": MAX_DELAY_MS}

    expanded = expand_sequence(seq, macros)
    assert expanded == [
        ("send", "AT+STATUS?"),
        ("delay", MAX_DELAY_MS),
        ("send", "AT+PING"),
        ("clear", None),
        ("send", "AT+RST"),
        ("delay", 100),
    ]
