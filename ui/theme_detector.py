from __future__ import annotations

import os
import subprocess

from PySide6.QtCore import Qt
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication


class SystemThemeDetector:
    def __init__(self, timeout_s: float = 0.75) -> None:
        self._timeout_s = timeout_s
        self._initial: str | None = None

    def portal_scheme(self) -> str | None:
        try:
            out = subprocess.check_output(
                [
                    "gdbus",
                    "call",
                    "--session",
                    "--dest",
                    "org.freedesktop.portal.Desktop",
                    "--object-path",
                    "/org/freedesktop/portal/desktop",
                    "--method",
                    "org.freedesktop.portal.Settings.Read",
                    "org.freedesktop.appearance",
                    "color-scheme",
                ],
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=self._timeout_s,
            )
        except Exception:
            return None
        if "uint32 1" in out:
            return "dark"
        if "uint32 2" in out or "uint32 0" in out:
            return "light"
        return None

    def current(self, app: QApplication) -> str:
        portal = self.portal_scheme()
        if portal in ("light", "dark"):
            return portal
        if "dark" in (os.environ.get("GTK_THEME") or "").lower():
            return "dark"
        hints = app.styleHints()
        cs = getattr(Qt, "ColorScheme", None)
        if hints is not None and cs is not None and hasattr(hints, "colorScheme"):
            scheme = hints.colorScheme()
            if scheme == cs.Dark:
                return "dark"
            if scheme == cs.Light:
                return "light"
        return "dark" if app.palette().color(QPalette.Window).lightness() < 128 else "light"

    def initial(self, app: QApplication, *, refresh: bool = False) -> str:
        if refresh or self._initial is None:
            self._initial = self.current(app)
        return self._initial