# -*- coding: utf-8 -*-
"""Menu and toolbar actions for the main window.

Each function receives the :class:`~src.main_window.MainWindow` instance, which
gives it access to the generated UI, the settings store and the serial worker.
Keeping the logic here keeps the window controller focused on wiring.
"""

from __future__ import annotations

import html
import json
import re
import urllib.request

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import QDialog, QFileDialog, QMessageBox

from .constants import (
    APP_AUTHOR,
    APP_NAME,
    APP_RELEASES_URL,
    APP_TAGS_API,
    APP_URL,
    APP_VERSION,
    DEFAULT_THEME,
    ICON_PATH,
)
from .theme import apply_windows_titlebar_theme, resolve_theme
from .ui_loader import load_ui_class


# ---------------------------------------------------------------------------
# Save / open
# ---------------------------------------------------------------------------
def save_terminal_as(window) -> None:
    """Prompt for a destination and write the terminal contents to it."""
    file_name, _ = QFileDialog.getSaveFileName(
        window, "Save terminal output", "", "Text files (*.txt);;All files (*)"
    )
    if not file_name:
        return
    try:
        with open(file_name, "w", encoding="utf-8") as handle:
            handle.write(window.ui.data_textEdit.toPlainText())
    except OSError as exc:
        QMessageBox.warning(window, "Save failed", f"Could not save the file:\n{exc}")
        return
    window.current_file = file_name


def save_terminal(window) -> None:
    """Save to the current file, or fall back to *Save As*."""
    current = getattr(window, "current_file", None)
    if not current:
        save_terminal_as(window)
        return
    try:
        with open(current, "w", encoding="utf-8") as handle:
            handle.write(window.ui.data_textEdit.toPlainText())
    except OSError as exc:
        QMessageBox.warning(window, "Save failed", f"Could not save the file:\n{exc}")


def new_terminal(window) -> None:
    """Start a fresh session: clear the terminal and forget the current file."""
    window.ui.data_textEdit.clear()
    window.current_file = None
    window.reset_counters()


# ---------------------------------------------------------------------------
# View
# ---------------------------------------------------------------------------
def set_advanced_view(window, enabled: bool) -> None:
    """Toggle the configuration side panel and the donate button."""
    window.ui.configPanel.setVisible(enabled)
    donate = getattr(window.ui, "donateButton", None)
    if donate is not None:
        donate.setVisible(enabled)


# ---------------------------------------------------------------------------
# Dialogs
# ---------------------------------------------------------------------------
def show_about(window) -> None:
    text = (
        f"<h3>{APP_NAME}</h3>"
        f"<p>Version {APP_VERSION}</p>"
        f"<p>A free, cross-platform serial (COM) port client for sending and "
        f"receiving data.</p>"
        f"<p>Author: {APP_AUTHOR}</p>"
        f"<p>Released under the GNU General Public License v3.</p>"
    )
    box = QMessageBox(window)
    box.setWindowTitle("About")
    if ICON_PATH.exists():
        # Use QIcon (not QPixmap on .ico directly) so Qt picks the high-res
        # frame instead of upscaling the 16x16 entry, and stays sharp on HiDPI.
        icon = QIcon(str(ICON_PATH))
        dpr = window.devicePixelRatioF() if window is not None else 1.0
        target = int(round(64 * dpr))
        pixmap = icon.pixmap(target, target)
        pixmap.setDevicePixelRatio(dpr)
        box.setIconPixmap(pixmap)
    else:
        box.setIcon(QMessageBox.Icon.Information)
    box.setTextFormat(Qt.TextFormat.RichText)
    box.setText(text)
    open_link = box.addButton("Open project page", QMessageBox.ButtonRole.ActionRole)
    box.addButton(QMessageBox.StandardButton.Close)
    box.exec()
    if box.clickedButton() is open_link:
        QDesktopServices.openUrl(QUrl(APP_URL))


_HELP_HTML_EN = """
<p>AFCOM is a cross-platform serial (COM port) client for talking to
microcontrollers, sensors, modems and development boards.</p>

<h3>Getting started</h3>
<ol>
  <li>Connect your device and click <b>Scan ports</b>.</li>
  <li>Select the <b>Port</b> and match baud rate, data bits, parity, stop bits
      and flow control (default <b>115200 8-N-1</b>).</li>
  <li>Click <b>Connect</b>. Incoming data appears with ANSI colour support.</li>
  <li>Type in the send box and press <b>Enter</b> (or click <b>Send</b>).</li>
</ol>

<h3>Quick Scripts (Macros)</h3>
<ul>
  <li>Click a script button above the send box to run it immediately.</li>
  <li>Click an empty slot or <b>+</b> to add a new script; right-click to
      <b>Run</b>, <b>Edit</b>, <b>Clear</b> or <b>Delete</b>.</li>
  <li>Scripts support multiple lines, <code># comment</code> lines and
      <code>#delay 500</code> (non-blocking pause in ms, up to 60 s).</li>
  <li>Click <b>▶ Flow</b> to open the drag-and-drop <b>Sequence Builder</b>
      and chain scripts, delays, custom commands and terminal clears (with
      optional repeat loop).</li>
</ul>

<h3>Keyboard shortcuts</h3>
<ul>
  <li><b>Enter</b> / <b>Ctrl+Enter</b> — send data</li>
  <li><b>Ctrl+1</b> to <b>Ctrl+4</b> — run the corresponding Quick Script or edit an empty slot</li>
  <li><b>↑</b> / <b>↓</b> — browse command history</li>
  <li><b>Ctrl+A</b> / <b>Ctrl+C</b> — select all / copy terminal text</li>
  <li><b>Ctrl+F</b> — find in terminal; <b>Enter</b> / <b>Shift+Enter</b> next/previous match, <b>Esc</b> closes</li>
</ul>

<h3>Useful features</h3>
<ul>
  <li><b>☀ / ☾</b> next to <b>Clear</b> toggles only the terminal theme.</li>
  <li><b>View → Basic View</b> hides the configuration panel.</li>
  <li><b>Settings → Preferences</b> configures app &amp; terminal theme, font,
      max lines, auto-scroll, line wrap, encoding, timestamps, local echo and
      remembering the last port &amp; baud rate.</li>
  <li><b>File → Save / Save As</b> writes terminal output to a text file.</li>
</ul>

<h3>Legal</h3>
<p>Released under <b>GPLv3</b>. Uses PySide6 &amp; shiboken6 (LGPLv3) and
pySerial (BSD 3-Clause). See <b>Help → Legal</b> for full notices.</p>
"""

_HELP_HTML_TR = """
<p>AFCOM; mikrodenetleyiciler, sensörler, modemler ve geliştirme kartlarıyla
haberleşmek için çok platformlu bir seri port (COM) istemcisidir.</p>

<h3>Başlarken</h3>
<ol>
  <li>Cihazınızı bağlayın ve <b>Portları tara</b> butonuna tıklayın.</li>
  <li><b>Port</b> seçin; baud, veri biti, parite, dur biti ve akış kontrolü
      ayarlarını cihazınıza göre eşleştirin (varsayılan <b>115200 8-N-1</b>).</li>
  <li><b>Bağlan</b> butonuna tıklayın. Gelen veriler ANSI renkleriyle gösterilir.</li>
  <li>Gönderme kutusuna yazıp <b>Enter</b>'a basın (veya <b>Gönder</b>'e tıklayın).</li>
</ol>

<h3>Hızlı Scriptler (Makrolar)</h3>
<ul>
  <li>Gönderme kutusu üstündeki bir script butonuna tıklayarak anında çalıştırın.</li>
  <li>Boş bir alana veya <b>+</b> butonuna tıklayarak yeni script ekleyin; sağ tık
      menüsünden <b>Çalıştır</b>, <b>Düzenle</b>, <b>Temizle</b> veya <b>Sil</b> seçin.</li>
  <li>Scriptler çok satırlı komut, <code># yorum</code> ve
      <code>#delay 500</code> (ms bekleme, maks. 60 sn) destekler.</li>
  <li><b>▶ Akış</b> butonuna tıklayarak sürükle-bırak <b>Akış Oluşturucu</b>'yu
      açıp scriptleri, beklemeleri, özel komutları ve terminal temizlemeyi art
      arda zincirleyebilirsiniz (isteğe bağlı döngü ile).</li>
</ul>

<h3>Klavye kısayolları</h3>
<ul>
  <li><b>Enter</b> / <b>Ctrl+Enter</b> — veri gönder</li>
  <li><b>Ctrl+1</b> – <b>Ctrl+4</b> — ilgili Hızlı Scripti çalıştır veya boş yuvayı düzenle</li>
  <li><b>↑</b> / <b>↓</b> — komut geçmişinde gezin</li>
  <li><b>Ctrl+A</b> / <b>Ctrl+C</b> — tümünü seç / kopyala</li>
  <li><b>Ctrl+F</b> — terminalde ara; <b>Enter</b> / <b>Shift+Enter</b> sonraki/önceki eşleşme, <b>Esc</b> kapatır</li>
</ul>

<h3>Faydalı özellikler</h3>
<ul>
  <li><b>Temizle</b> yanındaki <b>☀ / ☾</b> butonu sadece terminal temasını değiştirir.</li>
  <li><b>Görünüm → Basit Görünüm</b> yan paneli gizler.</li>
  <li><b>Ayarlar → Tercihler</b> üzerinden tema, yazı tipi, maks. satır,
      otomatik kaydırma, satır sarma, kodlama, zaman damgası, local echo ve
      son port/baud hatırlama ayarlarını yapabilirsiniz.</li>
  <li><b>Dosya → Kaydet / Farklı Kaydet</b> terminal çıktısını metin dosyasına yazar.</li>
</ul>

<h3>Yasal Bilgiler</h3>
<p><b>GPLv3</b> lisansı ile dağıtılır. PySide6 &amp; shiboken6 (LGPLv3) ve
pySerial (BSD 3-Clause) kullanır. Ayrıntılar için <b>Yardım → Yasal Bilgiler</b>.</p>
"""


def show_help(window) -> None:
    dialog = QDialog(window)
    ui_class = load_ui_class("help", "Ui_HelpDialog")
    ui = ui_class()
    ui.setupUi(dialog)
    is_tr = window.settings.get("language", "en") == "tr"
    dialog.setWindowTitle("Yardım" if is_tr else "Help")
    ui.helpTitleLabel.setText(f"{APP_NAME} — {'Yardım' if is_tr else 'Help'}")
    ui.helpTextEdit.setHtml(_HELP_HTML_TR if is_tr else _HELP_HTML_EN)
    theme = window.settings.get("theme", DEFAULT_THEME)
    apply_windows_titlebar_theme(dialog, resolve_theme(theme) == "dark")
    dialog.exec()


_LEGAL_HTML = f"""
<h2>{APP_NAME} — Legal &amp; Third-Party Notices</h2>
<p><b>Version:</b> {APP_VERSION}<br>
<b>Author:</b> {APP_AUTHOR}<br>
<b>Repository:</b> <a href="{APP_URL}">{APP_URL}</a></p>

<h3>Application License</h3>
<p>{APP_NAME} is free software: you can redistribute it and/or modify it under
the terms of the <b>GNU General Public License v3.0 (GPLv3)</b> as published by
the Free Software Foundation, either version 3 of the License, or (at your
option) any later version.</p>
<p>This program is distributed in the hope that it will be useful, but
<b>WITHOUT ANY WARRANTY</b>; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public
License for more details.</p>

<h3>Third-Party Libraries</h3>
<ul>
  <li><b>PySide6 &amp; shiboken6 (Qt for Python)</b> — Licensed under the
      <b>GNU Lesser General Public License v3.0 (LGPLv3)</b> (or Qt Commercial
      License). Copyright &copy; The Qt Company Ltd.</li>
  <li><b>pySerial</b> — Licensed under the <b>BSD 3-Clause License</b>.
      Provides cross-platform serial port access.</li>
  <li><b>Python Standard Library</b> — Licensed under the
      <b>Python Software Foundation License (PSFL)</b>.</li>
</ul>

<p>All third-party runtime libraries above are compatible with the
<b>GPLv3</b> license.</p>

<h3>Privacy &amp; Network Usage</h3>
<p>{APP_NAME} operates locally on your device and does not collect, log, or
transmit serial port data or telemetry. Network requests are only initiated when
you explicitly select <i>Check for Updates</i> (which queries the GitHub Tags
API) or open external project/support links.</p>
"""


def show_legal(window) -> None:
    dialog = QDialog(window)
    ui_class = load_ui_class("help", "Ui_HelpDialog")
    ui = ui_class()
    ui.setupUi(dialog)
    dialog.setWindowTitle("Legal")
    ui.helpTitleLabel.setText(f"{APP_NAME} — Legal")
    ui.helpTextEdit.setHtml(_LEGAL_HTML)
    theme = window.settings.get("theme", DEFAULT_THEME)
    apply_windows_titlebar_theme(dialog, resolve_theme(theme) == "dark")
    dialog.exec()


# ---------------------------------------------------------------------------
# Updates
# ---------------------------------------------------------------------------
_MAX_UPDATE_RESPONSE_BYTES = 256 * 1024
_VERSION_RE = re.compile(r"^[0-9][0-9A-Za-z.\-+]*$")


def _extract_latest_version(tags) -> str | None:
    """Safely extract and validate the newest version string from GitHub tags."""
    if not isinstance(tags, list) or not tags:
        return None
    first = tags[0]
    if not isinstance(first, dict):
        return None
    raw = str(first.get("name", "")).lstrip("v").strip()
    if not raw or not _VERSION_RE.match(raw):
        return None
    return raw


def check_for_updates(window) -> None:
    """Compare the newest GitHub tag with the running version."""
    try:
        request = urllib.request.Request(APP_TAGS_API, headers={"User-Agent": APP_NAME})
        with urllib.request.urlopen(request, timeout=6) as response:
            raw_bytes = response.read(_MAX_UPDATE_RESPONSE_BYTES + 1)
        if len(raw_bytes) > _MAX_UPDATE_RESPONSE_BYTES:
            raise ValueError("Update response exceeded size limit.")
        tags = json.loads(raw_bytes.decode("utf-8"))
    except Exception as exc:  # network, JSON, etc.
        QMessageBox.warning(
            window, "Check for Updates", f"Could not check for updates:\n{exc}"
        )
        return

    latest = _extract_latest_version(tags)
    if latest is None:
        QMessageBox.information(window, "Check for Updates", "No releases were found.")
        return

    if latest == APP_VERSION:
        QMessageBox.information(
            window, "Check for Updates", f"You are running the latest version ({APP_VERSION})."
        )
        return

    safe_latest = html.escape(latest)
    safe_current = html.escape(APP_VERSION)
    box = QMessageBox(window)
    box.setWindowTitle("Update available")
    box.setIcon(QMessageBox.Icon.Information)
    box.setTextFormat(Qt.TextFormat.RichText)
    box.setText(
        f"A newer version is available: <b>{safe_latest}</b><br>"
        f"You are running <b>{safe_current}</b>."
    )
    download = box.addButton("Open download page", QMessageBox.ButtonRole.AcceptRole)
    box.addButton(QMessageBox.StandardButton.Close)
    box.exec()
    if box.clickedButton() is download:
        QDesktopServices.openUrl(QUrl(APP_RELEASES_URL))
