from __future__ import annotations

import os
import time

from PySide6.QtCore import QObject, Qt, QTimer, Slot
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication

from ui.theme_detector import SystemThemeDetector
from ui.theme_palette import ThemePalette

try:
    from PySide6.QtDBus import QDBusConnection, QDBusVariant
except ImportError:  # pragma: no cover
    QDBusConnection = None
    QDBusVariant = None

VALID_MODES = ("auto", "light", "dark")

_DETECTOR = SystemThemeDetector()
_LAST_APPLIED: str | None = None

__all__ = [
    "ThemePalette",
    "SystemThemeDetector",
    "ThemeWatcher",
    "VALID_MODES",
    "detect_system_theme",
    "apply_theme",
]


class ThemeWatcher(QObject):
    def __init__(
        self,
        app: QApplication,
        get_mode,
        interval_ms: int = 4000,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._app = app
        self._get_mode = get_mode
        self._detector = SystemThemeDetector()
        self._interval_ms = max(1000, int(interval_ms))
        self._last = self._detector.initial(app)
        self._connected = False
        self._backoff_until = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll)

    def start(self) -> None:
        self._last = self._detector.current(self._app)
        self._connected = self._connect_dbus()
        self._timer.setInterval(15000 if self._connected else self._interval_ms)
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()
        if self._connected and QDBusConnection is not None:
            try:
                QDBusConnection.sessionBus().disconnect(
                    "org.freedesktop.portal.Desktop",
                    "/org/freedesktop/portal/desktop",
                    "org.freedesktop.portal.Settings",
                    "SettingChanged",
                    self,
                    "1_onPortalSettingChanged(QString,QString,QDBusVariant)",
                )
            except Exception:
                pass
            self._connected = False

    def _connect_dbus(self) -> bool:
        if QDBusConnection is None or QDBusVariant is None:
            return False
        bus = QDBusConnection.sessionBus()
        if not bus.isConnected():
            return False
        try:
            return bool(
                bus.connect(
                    "org.freedesktop.portal.Desktop",
                    "/org/freedesktop/portal/desktop",
                    "org.freedesktop.portal.Settings",
                    "SettingChanged",
                    self,
                    "1_onPortalSettingChanged(QString,QString,QDBusVariant)",
                )
            )
        except TypeError:
            return False

    @Slot(str, str, QDBusVariant)
    def _onPortalSettingChanged(self, namespace: str, key: str, _value) -> None:
        if namespace == "org.freedesktop.appearance" and key == "color-scheme":
            self._backoff_until = 0.0
            self._poll()

    def _poll(self) -> None:
        if self._get_mode() != "auto":
            return
        if (os.environ.get("OEP_THEME") or "").strip().lower() in ("light", "dark"):
            return
        now = time.monotonic()
        if now < self._backoff_until:
            return
        portal = self._detector.portal_scheme()
        if portal is None:
            self._backoff_until = now + 8.0
            current = self._detector.current(self._app)
        else:
            current = portal
        if current != self._last:
            self._last = current
            apply_theme(self._app, "auto")


def detect_system_theme(app: QApplication, *, refresh: bool = False) -> str:
    return _DETECTOR.initial(app, refresh=refresh)


def apply_theme(app: QApplication, mode: str = "auto", *, force: bool = False) -> str:
    global _LAST_APPLIED
    normalized = mode.strip().lower() if mode else "auto"
    if normalized not in VALID_MODES:
        normalized = "auto"

    if normalized == "auto":
        env = (os.environ.get("OEP_THEME") or "").strip().lower()
        effective = env if env in ("light", "dark") else _DETECTOR.initial(app, refresh=True)
    else:
        effective = normalized

    if not force and effective == _LAST_APPLIED:
        return effective

    if (app.style() and app.style().objectName().lower()) != "fusion":
        app.setStyle("Fusion")
    app.setPalette(ThemePalette.for_scheme(effective))

    hints = app.styleHints()
    cs = getattr(Qt, "ColorScheme", None)
    if hints is not None and cs is not None and hasattr(hints, "setColorScheme"):
        target = cs.Dark if effective == "dark" else cs.Light
        if hints.colorScheme() != target:
            hints.setColorScheme(target)

    for widget in app.topLevelWidgets():
        widget.setPalette(QPalette())
        st = widget.style()
        st.unpolish(widget)
        st.polish(widget)
        widget.update()

    _LAST_APPLIED = effective
    return effective