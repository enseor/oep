from __future__ import annotations

import os
import subprocess
import time

from PySide6.QtCore import QObject, QTimer, Qt, Slot
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

try:
    from PySide6.QtDBus import QDBusConnection, QDBusVariant
except ImportError:  # pragma: no cover
    QDBusConnection = None
    QDBusVariant = None

VALID_MODES = ("auto", "light", "dark")
_INITIAL_SYSTEM_THEME: str | None = None
_LAST_APPLIED_EFFECTIVE: str | None = None


def _build_light_palette() -> QPalette:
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


def _build_dark_palette() -> QPalette:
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


_LIGHT_PALETTE: QPalette = _build_light_palette()
_DARK_PALETTE: QPalette = _build_dark_palette()


def _portal_color_scheme() -> str | None:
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
            timeout=0.75,
        )
    except Exception:
        return None

    if "uint32 1" in out:
        return "dark"
    if "uint32 2" in out or "uint32 0" in out:
        return "light"
    return None


def _detect_from_qt_and_env(app: QApplication) -> str:
    portal = _portal_color_scheme()
    if portal in ("light", "dark"):
        return portal

    gtk_theme = (os.environ.get("GTK_THEME") or "").lower()
    if "dark" in gtk_theme:
        return "dark"

    hints = app.styleHints()
    color_scheme = getattr(Qt, "ColorScheme", None)
    if hints is not None and color_scheme is not None and hasattr(hints, "colorScheme"):
        scheme = hints.colorScheme()
        if scheme == color_scheme.Dark:
            return "dark"
        if scheme == color_scheme.Light:
            return "light"

    bg = app.palette().color(QPalette.Window)
    return "dark" if bg.lightness() < 128 else "light"


def detect_system_theme(app: QApplication, *, refresh: bool = False) -> str:
    global _INITIAL_SYSTEM_THEME
    if refresh or _INITIAL_SYSTEM_THEME is None:
        _INITIAL_SYSTEM_THEME = _detect_from_qt_and_env(app)
    return _INITIAL_SYSTEM_THEME


def apply_theme(app: QApplication, mode: str = "auto", *, force: bool = False) -> str:
    global _LAST_APPLIED_EFFECTIVE

    normalized = mode.strip().lower() if mode else "auto"
    if normalized not in VALID_MODES:
        normalized = "auto"

    if normalized == "auto":
        env_override = (os.environ.get("OEP_THEME") or "").strip().lower()
        if env_override in ("light", "dark"):
            effective = env_override
        else:
            effective = detect_system_theme(app, refresh=True)
    else:
        effective = normalized

    if not force and effective == _LAST_APPLIED_EFFECTIVE:
        return effective

    palette = _DARK_PALETTE if effective == "dark" else _LIGHT_PALETTE

    style = app.style()
    if style is None or style.objectName().lower() != "fusion":
        app.setStyle("Fusion")

    app.setPalette(palette)

    hints = app.styleHints()
    color_scheme = getattr(Qt, "ColorScheme", None)
    if hints is not None and color_scheme is not None and hasattr(hints, "setColorScheme"):
        target = color_scheme.Dark if effective == "dark" else color_scheme.Light
        if hints.colorScheme() != target:
            hints.setColorScheme(target)

    for widget in app.topLevelWidgets():
        widget.setPalette(QPalette())
        w_style = widget.style()
        w_style.unpolish(widget)
        w_style.polish(widget)
        widget.update()

    _LAST_APPLIED_EFFECTIVE = effective
    return effective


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
        self._base_interval_ms = max(1000, int(interval_ms))
        self._last_effective = detect_system_theme(app)
        self._dbus_connected = False
        self._backoff_until = 0.0

        self._timer = QTimer(self)
        self._timer.setSingleShot(False)
        self._timer.timeout.connect(self._poll)

    def start(self) -> None:
        self._last_effective = _detect_from_qt_and_env(self._app)
        self._dbus_connected = self._connect_portal_signal()
        self._timer.setInterval(15000 if self._dbus_connected else self._base_interval_ms)
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()
        if self._dbus_connected and QDBusConnection is not None:
            bus = QDBusConnection.sessionBus()
            try:
                bus.disconnect(
                    "org.freedesktop.portal.Desktop",
                    "/org/freedesktop/portal/desktop",
                    "org.freedesktop.portal.Settings",
                    "SettingChanged",
                    self,
                    "1_onPortalSettingChanged(QString,QString,QDBusVariant)",
                )
            except Exception:
                pass
            self._dbus_connected = False

    def _connect_portal_signal(self) -> bool:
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

        portal = _portal_color_scheme()
        if portal is None:
            self._backoff_until = now + 8.0
            current = _detect_from_qt_and_env(self._app)
        else:
            current = portal

        if current != self._last_effective:
            self._last_effective = current
            apply_theme(self._app, "auto")