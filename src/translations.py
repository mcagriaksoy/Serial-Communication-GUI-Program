# -*- coding: utf-8 -*-
"""Very small runtime translation table (English / Turkish).

Only the user interface strings that matter are translated.  Missing keys fall
back to English, so adding a new language (or a new string) never breaks the
application.
"""

from __future__ import annotations

LANGUAGES = {"en": "English", "tr": "Türkçe"}

_EN = {
    "menu.file": "File",
    "menu.edit": "Edit",
    "menu.settings": "Settings",
    "menu.connection": "Connection",
    "menu.view": "View",
    "menu.help": "Help",
    "action.new": "New",
    "action.save": "Save",
    "action.save_as": "Save As…",
    "action.exit": "Exit",
    "action.copy": "Copy",
    "action.select_all": "Select All",
    "action.find": "Find…",
    "action.clear_screen": "Clear Screen",
    "action.clear_buffer": "Clear Buffers",
    "action.reset_terminal": "Reset Terminal",
    "action.preferences": "Preferences…",
    "action.basic_view": "Basic View",
    "action.advanced_view": "Advanced View",
    "action.help": "Help",
    "action.about": "About",
    "action.legal": "Legal",
    "action.check_updates": "Check for Updates",
    "group.connection": "Connection",
    "group.device": "Device",
    "label.port": "Port",
    "label.baud": "Baud",
    "label.databits": "Data",
    "label.timeout": "Timeout",
    "label.parity": "Parity",
    "label.stopbits": "Stop",
    "label.flow": "Flow",
    "label.lineending": "Line end",
    "label.status": "Status",
    "label.terminal": "Terminal",
    "label.send": "Send",
    "button.connect": "Connect",
    "button.disconnect": "Disconnect",
    "button.send": "Send",
    "button.scan": "Scan ports",
    "button.support": "Support",
    "status.connected": "Connected",
    "status.disconnected": "Disconnected",
    "status.idle": "Not connected",
    "terminal.placeholder": "Received data will appear here…",
    "terminal.theme_tooltip": "Toggle terminal light/dark theme",
    "terminal.hex_label": "HEX",
    "terminal.hex_tooltip": "Toggle HEX view for received data",
    "send.placeholder": "Type data to send and press Enter…",
    "find.placeholder": "Find in terminal…",
    "find.no_results": "No results",
    "find.previous": "Previous match (Shift+Enter)",
    "find.next": "Next match (Enter)",
    "find.close": "Close (Esc)",
    "label.scripts": "Scripts",
    "macro.empty_tooltip": "Empty slot — click to add a script",
    "macro.run": "Run",
    "macro.edit": "Edit…",
    "macro.clear": "Clear",
    "macro.delete": "Delete slot",
    "macro.add_tooltip": "Add a new script slot",
    "seq.button": "Flow",
    "seq.tooltip": "Open drag-and-drop sequence runner",
    "seq.dialog_title": "Sequence Builder",
    "seq.import": "Import JSON…",
    "seq.export": "Export JSON…",
    "seq.import_error": "Could not read this file. Choose a valid Quick Scripts and Flow backup.",
    "seq.export_error": "Could not save the backup. Choose a writable location.",
    "seq.available": "Available Blocks",
    "seq.steps": "Sequence (drag to reorder)",
    "seq.add": "Add →",
    "seq.remove": "Remove",
    "seq.clear": "Clear",
    "seq.repeat": "Repeat (loop)",
    "seq.run": "Run",
    "seq.stop": "Stop",
    "seq.delay_title": "Delay",
    "seq.delay_prompt": "Pause duration (ms):",
    "seq.send_title": "Send text",
    "seq.send_prompt": "Command to send:",
    "macro.dialog_title": "Edit Script",
    "macro.name": "Name",
    "macro.script": "Script",
    "macro.placeholder": "AT+STATUS?\n#delay 500\nAT+RST",
    "macro.not_connected": "Connect to a serial port before running a script.",
}

_TR = {
    "menu.file": "Dosya",
    "menu.edit": "Düzen",
    "menu.settings": "Ayarlar",
    "menu.connection": "Bağlantı",
    "menu.view": "Görünüm",
    "menu.help": "Yardım",
    "action.new": "Yeni",
    "action.save": "Kaydet",
    "action.save_as": "Farklı Kaydet…",
    "action.exit": "Çıkış",
    "action.copy": "Kopyala",
    "action.select_all": "Tümünü Seç",
    "action.find": "Bul…",
    "action.clear_screen": "Ekranı Temizle",
    "action.clear_buffer": "Tamponları Temizle",
    "action.reset_terminal": "Terminali Sıfırla",
    "action.preferences": "Tercihler…",
    "action.basic_view": "Basit Görünüm",
    "action.advanced_view": "Gelişmiş Görünüm",
    "action.help": "Yardım",
    "action.about": "Hakkında",
    "action.legal": "Yasal Bilgiler",
    "action.check_updates": "Güncellemeleri Denetle",
    "group.connection": "Bağlantı",
    "group.device": "Cihaz",
    "label.port": "Port",
    "label.baud": "Baud",
    "label.databits": "Veri",
    "label.timeout": "Süre",
    "label.parity": "Parite",
    "label.stopbits": "Dur",
    "label.flow": "Akış",
    "label.lineending": "Satır sonu",
    "label.status": "Durum",
    "label.terminal": "Terminal",
    "label.send": "Gönder",
    "button.connect": "Bağlan",
    "button.disconnect": "Bağlantıyı Kes",
    "button.send": "Gönder",
    "button.scan": "Portları tara",
    "button.support": "Destek",
    "status.connected": "Bağlı",
    "status.disconnected": "Bağlı değil",
    "status.idle": "Bağlı değil",
    "terminal.placeholder": "Alınan veriler burada görünecek…",
    "terminal.theme_tooltip": "Terminal açık/koyu temasını değiştir",
    "terminal.hex_label": "HEX",
    "terminal.hex_tooltip": "Alınan veriler için HEX görünümünü aç/kapat",
    "send.placeholder": "Gönderilecek veriyi yazıp Enter'a basın…",
    "find.placeholder": "Terminalde bul…",
    "find.no_results": "Sonuç yok",
    "find.previous": "Önceki eşleşme (Shift+Enter)",
    "find.next": "Sonraki eşleşme (Enter)",
    "find.close": "Kapat (Esc)",
    "label.scripts": "Scriptler",
    "macro.empty_tooltip": "Boş alan — script eklemek için tıklayın",
    "macro.run": "Çalıştır",
    "macro.edit": "Düzenle…",
    "macro.clear": "Temizle",
    "macro.delete": "Alanı sil",
    "macro.add_tooltip": "Yeni script alanı ekle",
    "seq.button": "Akış",
    "seq.tooltip": "Sürükle-bırak script akışını aç",
    "seq.dialog_title": "Akış Oluşturucu",
    "seq.import": "JSON içe aktar…",
    "seq.export": "JSON dışa aktar…",
    "seq.import_error": "Dosya okunamadı. Geçerli bir script ve akış yedeği seçin.",
    "seq.export_error": "Yedek kaydedilemedi. Yazılabilir bir konum seçin.",
    "seq.available": "Kullanılabilir Bloklar",
    "seq.steps": "Akış (sürükleyerek sırala)",
    "seq.add": "Ekle →",
    "seq.remove": "Kaldır",
    "seq.clear": "Temizle",
    "seq.repeat": "Tekrarla (döngü)",
    "seq.run": "Çalıştır",
    "seq.stop": "Durdur",
    "seq.delay_title": "Bekleme",
    "seq.delay_prompt": "Bekleme süresi (ms):",
    "seq.send_title": "Metin gönder",
    "seq.send_prompt": "Gönderilecek komut:",
    "macro.dialog_title": "Script Düzenle",
    "macro.name": "Ad",
    "macro.script": "Script",
    "macro.placeholder": "AT+STATUS?\n#delay 500\nAT+RST",
    "macro.not_connected": "Script çalıştırmadan önce bir seri porta bağlanın.",
}

_TABLES = {"en": _EN, "tr": _TR}


class Translator:
    """Resolve translation keys for the active language."""

    def __init__(self, language: str = "en") -> None:
        self._language = language if language in _TABLES else "en"

    @property
    def language(self) -> str:
        return self._language

    def set_language(self, language: str) -> None:
        if language in _TABLES:
            self._language = language

    def tr(self, key: str, default: str | None = None) -> str:
        table = _TABLES.get(self._language, _EN)
        if key in table:
            return table[key]
        if key in _EN:
            return _EN[key]
        return default if default is not None else key
