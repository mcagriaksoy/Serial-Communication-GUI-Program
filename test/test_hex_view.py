# -*- coding: utf-8 -*-
"""Unit tests for :mod:`src.hex_view`."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.hex_view import bytes_to_hex


def test_bytes_to_hex_formats_space_separated_pairs():
    assert bytes_to_hex(b"Hello\n") == "48 65 6C 6C 6F 0A"


def test_bytes_to_hex_handles_empty_and_high_bytes():
    assert bytes_to_hex(b"") == ""
    assert bytes_to_hex(b"\x00\xff") == "00 FF"
