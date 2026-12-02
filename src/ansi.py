# -*- coding: utf-8 -*-
"""Helpers for turning raw serial data into safe, styled HTML.

Serial devices frequently emit ANSI escape sequences for colour.  Qt's rich
text renderer understands a small subset of HTML, so we translate the ANSI
sequences into ``<span>`` elements and HTML-escape everything else.  This keeps
received data from being interpreted as markup.
"""

from __future__ import annotations

import re
from html import escape

ANSI_ESCAPE_RE = re.compile(
    r"\x1b(?:\[[0-9;?]*[A-Za-z]|\][^\x07\x1b]*(?:\x07|\x1b\\)|\([A-Za-z0-9])"
)
_ANSI_TOKEN_RE = re.compile(
    r"\x1b(?:\[([0-9;?]*?)([A-Za-z])|\][^\x07\x1b]*(?:\x07|\x1b\\)|\([A-Za-z0-9])"
)

_FG_COLORS = {
    "30": "#2e3440",
    "31": "#e06c75",
    "32": "#98c379",
    "33": "#e5c07b",
    "34": "#61afef",
    "35": "#c678dd",
    "36": "#56b6c2",
    "37": "#d7dae0",
    "90": "#7f848e",
    "91": "#ff7b72",
    "92": "#7ee787",
    "93": "#f2cc60",
    "94": "#79c0ff",
    "95": "#d2a8ff",
    "96": "#56d4dd",
    "97": "#ffffff",
}

_BG_COLORS = {str(int(k) + 10): v for k, v in _FG_COLORS.items()}

_STANDARD_16 = [
    "#2e3440", "#e06c75", "#98c379", "#e5c07b",
    "#61afef", "#c678dd", "#56b6c2", "#d7dae0",
    "#7f848e", "#ff7b72", "#7ee787", "#f2cc60",
    "#79c0ff", "#d2a8ff", "#56d4dd", "#ffffff",
]


def _xterm_256_color(index: int) -> str | None:
    if not 0 <= index <= 255:
        return None
    if index < 16:
        return _STANDARD_16[index]
    if index < 232:
        n = index - 16
        r = (n // 36) % 6
        g = (n // 6) % 6
        b = n % 6
        steps = (0, 95, 135, 175, 215, 255)
        return f"#{steps[r]:02x}{steps[g]:02x}{steps[b]:02x}"
    gray = 8 + (index - 232) * 10
    return f"#{gray:02x}{gray:02x}{gray:02x}"


def _escape_text(value: str) -> str:
    escaped = escape(value)
    escaped = re.sub(
        r"(?m)(^ +| {2,})",
        lambda match: "&nbsp;" * len(match.group()),
        escaped,
    )
    return escaped.replace("\r\n", "<br>").replace("\n", "<br>").replace("\r", "<br>")


def strip_ansi_codes(text: str) -> str:
    """Return *text* with every ANSI escape sequence removed."""
    return ANSI_ESCAPE_RE.sub("", text)


class AnsiHtmlConverter:
    """Stateful ANSI-to-HTML converter so styles persist across serial chunks."""

    def __init__(self) -> None:
        self.fg: str | None = None
        self.bg: str | None = None
        self.bold = False
        self.italic = False
        self.underline = False

    def reset(self) -> None:
        """Reset active text attributes to defaults."""
        self.fg = None
        self.bg = None
        self.bold = False
        self.italic = False
        self.underline = False

    def _style_attr(self) -> str:
        styles: list[str] = []
        if self.fg is not None:
            styles.append(f"color:{self.fg}")
        if self.bg is not None:
            styles.append(f"background-color:{self.bg}")
        if self.bold:
            styles.append("font-weight:bold")
        if self.italic:
            styles.append("font-style:italic")
        if self.underline:
            styles.append("text-decoration:underline")
        return ";".join(styles)

    def _apply_sgr(self, raw_params: str) -> None:
        params = [p for p in raw_params.split(";") if p != ""] or ["0"]
        i = 0
        while i < len(params):
            param = params[i]
            if param == "0":
                self.reset()
            elif param == "1":
                self.bold = True
            elif param == "3":
                self.italic = True
            elif param == "4":
                self.underline = True
            elif param == "22":
                self.bold = False
            elif param == "23":
                self.italic = False
            elif param == "24":
                self.underline = False
            elif param in _FG_COLORS:
                self.fg = _FG_COLORS[param]
            elif param == "39":
                self.fg = None
            elif param in _BG_COLORS:
                self.bg = _BG_COLORS[param]
            elif param == "49":
                self.bg = None
            elif param in ("38", "48") and i + 1 < len(params):
                is_fg = param == "38"
                mode = params[i + 1]
                if mode == "5" and i + 2 < len(params):
                    try:
                        color = _xterm_256_color(int(params[i + 2]))
                    except ValueError:
                        color = None
                    if color is not None:
                        if is_fg:
                            self.fg = color
                        else:
                            self.bg = color
                    i += 2
                elif mode == "2" and i + 4 < len(params):
                    try:
                        r = max(0, min(255, int(params[i + 2])))
                        g = max(0, min(255, int(params[i + 3])))
                        b = max(0, min(255, int(params[i + 4])))
                        color = f"#{r:02x}{g:02x}{b:02x}"
                    except ValueError:
                        color = None
                    if color is not None:
                        if is_fg:
                            self.fg = color
                        else:
                            self.bg = color
                    i += 4
            i += 1

    def convert(self, text: str) -> str:
        """Convert *text* to a balanced HTML fragment using current state."""
        output: list[str] = []
        open_span = False

        def sync_span() -> None:
            nonlocal open_span
            if open_span:
                output.append("</span>")
                open_span = False
            style = self._style_attr()
            if style:
                output.append(f'<span style="{style}">')
                open_span = True

        # Open a span up front if a style carried over from the previous chunk.
        if self._style_attr():
            sync_span()

        index = 0
        for match in _ANSI_TOKEN_RE.finditer(text):
            plain = text[index:match.start()]
            if plain:
                output.append(_escape_text(plain))
            index = match.end()

            csi_params = match.group(1)
            csi_final = match.group(2)
            if csi_final == "m" and (csi_params is None or "?" not in csi_params):
                self._apply_sgr(csi_params or "")
                sync_span()

        tail = text[index:]
        if tail:
            output.append(_escape_text(tail))

        if open_span:
            output.append("</span>")
        return "".join(output)


def ansi_to_html(text: str) -> str:
    """Convert ANSI coloured text to an HTML fragment.

    The returned fragment is safe to pass to ``QTextEdit.insertHtml``: all
    literal text is HTML-escaped, and spans are balanced.
    """
    return AnsiHtmlConverter().convert(text)
