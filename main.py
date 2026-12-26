# -*- coding: utf-8 -*-
"""AFCOM - Serial Communication GUI Program."""

from src.app import run
from src.constants import APP_VERSION as __version__  # noqa: F401

if __name__ == "__main__":
    raise SystemExit(run())
