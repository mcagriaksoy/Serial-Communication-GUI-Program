# -*- coding: utf-8 -*-
"""Append-only log file for the raw bytes received from a serial device."""

from __future__ import annotations


class SessionLog:
    """Append received bytes to a file, flushing after every write."""

    def __init__(self, path: str) -> None:
        self._handle = open(path, "ab")

    def write(self, data: bytes) -> None:
        self._handle.write(data)
        self._handle.flush()

    def close(self) -> None:
        self._handle.close()
