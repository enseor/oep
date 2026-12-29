from __future__ import annotations

from PySide6.QtGui import QColor, QPalette


class ThemePalette:
    _cache: dict[str, QPalette] = {}

    @classmethod
    def for_scheme(cls, scheme: str) -> QPalette:
        key = "dark" if scheme == "dark" else "light"
        if key not in cls._cache:
            cls._cache[key] = cls._dark() if key == "dark" else cls._light()
        return cls._cache[key]

    @staticmethod
    def _light() -> QPalette:
        pal = QPalette()
        pal.setColor(QPalette.Window, QColor("#f4f5f7"))
        pal.setColor(QPalette.WindowText, QColor("#111318"))
        pal.setColor(QPalette.Base, QColor("#ffffff"))
        pal.setColor(QPalette.AlternateBase, QColor("#eceff3"))
        pal.setColor(QPalette.ToolTipBase, QColor("#ffffff"))
        pal.setColor(QPalette.ToolTipText, QColor("#111318"))
        pal.setColor(QPalette.Text, QColor("#111318"))
        pal.setColor(QPalette.Button, QColor("#e5e8ee"))
        pal.setColor(QPalette.ButtonText, QColor("#111318"))
        pal.setColor(QPalette.BrightText, QColor("#b91c1c"))
        pal.setColor(QPalette.Link, QColor("#1d4ed8"))
        pal.setColor(QPalette.Highlight, QColor("#2563eb"))
        pal.setColor(QPalette.HighlightedText, QColor("#ffffff"))
        pal.setColor(QPalette.Disabled, QPalette.Text, QColor("#7a8291"))
        pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor("#7a8291"))
        pal.setColor(QPalette.Disabled, QPalette.WindowText, QColor("#7a8291"))
        return pal

    @staticmethod
    def _dark() -> QPalette:
        pal = QPalette()
        pal.setColor(QPalette.Window, QColor("#202024"))
        pal.setColor(QPalette.WindowText, QColor("#f3f4f6"))
        pal.setColor(QPalette.Base, QColor("#16161a"))
        pal.setColor(QPalette.AlternateBase, QColor("#26262c"))
        pal.setColor(QPalette.ToolTipBase, QColor("#26262c"))
        pal.setColor(QPalette.ToolTipText, QColor("#f3f4f6"))
        pal.setColor(QPalette.Text, QColor("#f3f4f6"))
        pal.setColor(QPalette.Button, QColor("#2b2b32"))
        pal.setColor(QPalette.ButtonText, QColor("#f3f4f6"))
        pal.setColor(QPalette.BrightText, QColor("#f87171"))
        pal.setColor(QPalette.Link, QColor("#60a5fa"))
        pal.setColor(QPalette.Highlight, QColor("#3b82f6"))
        pal.setColor(QPalette.HighlightedText, QColor("#ffffff"))
        pal.setColor(QPalette.Disabled, QPalette.Text, QColor("#71717a"))
        pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor("#71717a"))
        pal.setColor(QPalette.Disabled, QPalette.WindowText, QColor("#71717a"))
        return pal