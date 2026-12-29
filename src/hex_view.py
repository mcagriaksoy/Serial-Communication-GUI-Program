# -*- coding: utf-8 -*-
"""Helpers for displaying raw serial bytes in hexadecimal view."""

from __future__ import annotations


def bytes_to_hex(data: bytes) -> str:
    """Format *data* as space-separated uppercase hex bytes."""
    return " ".join(f"{byte:02X}" for byte in data)
