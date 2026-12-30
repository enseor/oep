from __future__ import annotations

from importlib import metadata
import os
from pathlib import Path
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from core.base_stats import BaseStats
from core.i18n import set_locale, t
from core.profiles import RomProfile
from core.rom_io import RomFile
from ui.base_stats_form import BaseStatsForm
from ui.constants import BASE_DIR, DEFAULT_PROFILE_PATH
from ui.theme import ThemeWatcher, apply_theme

GAME_CODE_LANG_MAP: dict[str, str] = {
    "S": "es",
    "E": "en",
    "F": "fr",
    "I": "it",
    "D": "de",
}

SUPPORTED_LANGUAGES: tuple[tuple[str, str], ...] = (
    ("de", "Alemán (DE)"),
    ("en", "Inglés (EN)"),
    ("es", "Español (ES)"),
    ("fr", "Francés (FR)"),
    ("it", "Italiano (IT)"),
)


class MainWindow(QMainWindow):
    def __init__(self, profile_path: Path = DEFAULT_PROFILE_PATH) -> None:
        super().__init__()
        self.resize(1080, 680)

        self.profile_path = profile_path
        self.profile: RomProfile | None = None
        self.rom: RomFile | None = None
        self.species_entries: list[tuple[int, str]] = []
        self.current_species_id: int | None = None
        self.current_stats: BaseStats | None = None
        self.dirty = False
        self._last_rom_info: tuple[str, str, str, int, int] | None = None
        self._current_locale = "en"
        self._lang_actions: dict[str, QAction] = {}

        self._build_menu_bar()
        self._build_ui()
        self._load_profile()
        self.retranslate_ui()
        self.theme_mode = "auto"
        app = QApplication.instance()
        if isinstance(app, QApplication):
            self._theme_watcher = ThemeWatcher(
                app,
                get_mode=lambda: self.theme_mode,
                interval_ms=1500,
                parent=self,
            )
            self._theme_watcher.start()

    def _build_menu_bar(self) -> None:
        menu_bar = self.menuBar()

        # Archivo
        self.menu_file = menu_bar.addMenu("&Archivo")

        self.action_open = QAction("&Abrir ROM...", self)
        self.action_open.setShortcut("Ctrl+O")
        self.action_open.triggered.connect(self._on_open_rom)
        self.menu_file.addAction(self.action_open)

        self.action_save = QAction("&Guardar ROM", self)
        self.action_save.setShortcut("Ctrl+S")
        self.action_save.setEnabled(False)
        self.action_save.triggered.connect(self._on_save_rom)
        self.menu_file.addAction(self.action_save)

        self.menu_file.addSeparator()

        self.action_exit = QAction("&Salir", self)
        self.action_exit.setShortcut("Ctrl+Q")
        self.action_exit.triggered.connect(self.close)
        self.menu_file.addAction(self.action_exit)

        # Opciones -> Idioma
        self.menu_options = menu_bar.addMenu("&Opciones")
        self.menu_language = self.menu_options.addMenu("&Idioma")

        lang_group = QActionGroup(self)
        lang_group.setExclusive(True)
        self._lang_actions.clear()

        for code, label in SUPPORTED_LANGUAGES:
            action = QAction(label, self)
            action.setCheckable(True)
            action.setData(code)
            action.triggered.connect(lambda checked, c=code: self._on_select_language(c))
            lang_group.addAction(action)
            self.menu_language.addAction(action)
            self._lang_actions[code] = action

        # Ayuda -> Acerca de
        self.menu_help = menu_bar.addMenu("A&yuda")
        self.action_about = QAction("&Acerca de...", self)
        self.action_about.triggered.connect(self._show_about_dialog)
        self.menu_help.addAction(self.action_about)

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        main_layout = QVBoxLayout(root)

        top_bar = QHBoxLayout()
        self.lbl_rom_info = QLabel()
        self.lbl_rom_info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        top_bar.addWidget(self.lbl_rom_info, stretch=1)
        main_layout.addLayout(top_bar)

        body = QHBoxLayout()

        left_panel = QVBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.textChanged.connect(self._on_filter_species)

        self.species_list = QListWidget()
        self.species_list.currentItemChanged.connect(self._on_species_selected)

        left_panel.addWidget(self.search_input)
        left_panel.addWidget(self.species_list)
        body.addLayout(left_panel, stretch=2)

        self.editor_form = BaseStatsForm()
        self.editor_form.changed.connect(self._on_form_changed)
        body.addWidget(self.editor_form, stretch=3)

        main_layout.addLayout(body)

    def _resolve_locale(self, profile: RomProfile | None, game_code: str = "") -> str:
        explicit = getattr(profile, "language", None) or getattr(profile, "locale", None)
        if isinstance(explicit, str) and explicit.strip():
            return explicit.strip().lower().split("-")[0].split("_")[0]

        code = (game_code or getattr(profile, "game_code", "") or "").strip().upper()
        if len(code) >= 4:
            return GAME_CODE_LANG_MAP.get(code[3], "en")
        return "en"

    def _sync_language_check(self, locale: str) -> None:
        self._current_locale = locale if locale in self._lang_actions else "en"
        for code, action in self._lang_actions.items():
            action.setChecked(code == self._current_locale)

    def _on_select_language(self, locale: str) -> None:
        if locale == self._current_locale:
            return
        self._current_locale = locale
        set_locale(locale)
        self._sync_language_check(locale)
        self.retranslate_ui()
        if self.rom is not None and self.profile is not None:
            self._populate_species_list()

    def _app_version(self) -> str:
        try:
            return metadata.version("oep")
        except Exception:
            return "dev"

    def _show_about_dialog(self) -> None:
        version = self._app_version()
        QMessageBox.about(
            self,
            "Acerca de OEP",
            (
                f"<b>OEP</b> — Versión {version}<br><br>"
                "Herramienta de escritorio para inspección y edición de ROMs "
                "de Pokémon (Generación 3), con soporte multiidioma y "
                "sincronización dinámica de tema claro/oscuro."
            ),
        )

    def retranslate_ui(self) -> None:
        title = t("app.title")
        if self.dirty:
            title = f"{title} *"
        self.setWindowTitle(title)

        self.action_open.setText(t("main.open_rom"))
        self.action_save.setText(t("main.save_rom"))
        self.search_input.setPlaceholderText(t("main.search_placeholder"))

        if self._last_rom_info is None:
            self.lbl_rom_info.setText(t("main.no_rom_loaded"))
        else:
            rom_name, game_code, profile_label, stats_off, names_off = self._last_rom_info
            self.lbl_rom_info.setText(
                t(
                    "main.rom_info",
                    rom_name=rom_name,
                    game_code=game_code,
                    profile=profile_label,
                    base_stats_offset=f"0x{stats_off:X}",
                    species_names_offset=f"0x{names_off:X}",
                )
            )

        if hasattr(self.editor_form, "retranslate_ui"):
            self.editor_form.retranslate_ui()

    def _load_profile(self) -> None:
        if not self.profile_path.exists():
            return

        self.profile = RomProfile.from_json(self.profile_path)
        locale = self._resolve_locale(self.profile)
        self._current_locale = locale
        set_locale(locale)
        self._sync_language_check(locale)
        self.editor_form.set_max_species_id(self.profile.num_species - 1)
        self.editor_form.set_growth_rates(self.profile.growth_rates)

    def _find_profile_by_code(self, game_code: str) -> Path | None:
        code = game_code.strip().lower()
        profiles_dir = BASE_DIR / "data" / "profiles"
        for candidate in sorted(profiles_dir.rglob("*.json")):
            if candidate.stem.lower() == code:
                return candidate
        return None

    def _on_open_rom(self) -> None:
        if self.dirty and not self._confirm_discard_changes():
            return

        start_dir = str(getattr(self, "_last_rom_dir", BASE_DIR))
        raw_filter = t("dialog.open_rom.filter")
        rom_filter = (
            raw_filter
            if "*." in raw_filter
            else "ROM GBA (*.gba *.GBA);;All files (*)"
        )

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            t("dialog.open_rom.title"),
            start_dir,
            rom_filter,
        )
        if not file_path:
            return

        rom_path = Path(file_path)
        self._last_rom_dir = rom_path.parent

        try:
            with rom_path.open("rb") as f:
                header = f.read(0xB0)
        except Exception as exc:
            QMessageBox.critical(self, t("error.read_header.title"), str(exc))
            return

        if len(header) < 0xB0:
            QMessageBox.critical(self, t("error.invalid_rom.title"), t("error.invalid_rom.body"))
            return

        game_code = header[0xAC:0xB0].decode("ascii", errors="replace").strip()
        profile_path = self._find_profile_by_code(game_code)
        if profile_path is None:
            QMessageBox.warning(
                self,
                t("error.profile_not_found.title"),
                t("error.profile_not_found.body", game_code=game_code),
            )
            return

        try:
            profile = RomProfile.from_json(profile_path)
            if profile.game_code.strip().upper() != game_code.upper():
                QMessageBox.warning(
                    self,
                    t("error.code_mismatch.title"),
                    t(
                        "error.code_mismatch.body",
                        profile=profile_path.name,
                        profile_code=profile.game_code,
                        game_code=game_code,
                    ),
                )
                return
            rom = RomFile(rom_path, profile)
        except Exception as exc:
            QMessageBox.critical(self, t("error.open_rom.title"), str(exc))
            return

        self.profile_path = profile_path
        self.profile = profile
        self.rom = rom
        locale = self._resolve_locale(profile, game_code)
        self._current_locale = locale
        set_locale(locale)
        self._sync_language_check(locale)

        self.editor_form.set_max_species_id(profile.num_species - 1)
        self.editor_form.set_growth_rates(profile.growth_rates)
        self._mark_dirty(False)
        self.action_save.setEnabled(True)

        self._last_rom_info = (
            rom_path.name,
            game_code,
            f"{profile_path.parent.name}/{profile_path.name}",
            rom.base_stats_offset,
            rom.species_names_offset,
        )
        self.retranslate_ui()
        self._populate_species_list()

    def _populate_species_list(self) -> None:
        if self.rom is None or self.profile is None:
            return

        empty_label = t("species.empty")
        self.species_entries = [
            (species_id, self.rom.read_species_name(species_id) or empty_label)
            for species_id in range(self.profile.num_species)
        ]
        self._on_filter_species(self.search_input.text())

    def _on_filter_species(self, query: str) -> None:
        needle = query.strip().lower()
        self.species_list.blockSignals(True)
        self.species_list.clear()

        for species_id, name in self.species_entries:
            label = f"{species_id:3d} — {name}"
            if not needle or needle in name.lower() or needle == str(species_id):
                item = QListWidgetItem(label)
                item.setData(Qt.UserRole, species_id)
                self.species_list.addItem(item)

        self.species_list.blockSignals(False)
        if self.species_list.count() > 0:
            self.species_list.setCurrentRow(0)

    def _on_species_selected(
        self, current: QListWidgetItem | None, _previous: QListWidgetItem | None
    ) -> None:
        if self.rom is None or current is None:
            return

        species_id = int(current.data(Qt.UserRole))
        stats = self.rom.read_base_stats(species_id)
        name = dict(self.species_entries).get(species_id, t("species.unknown"))

        self.current_species_id = species_id
        self.current_stats = stats
        self.editor_form.load_stats(species_id, name, stats)
        self._mark_dirty(False)

    def _on_form_changed(self) -> None:
        if self.rom is None or self.current_species_id is None or self.current_stats is None:
            return

        self.editor_form.apply_to_stats(self.current_stats)
        self._mark_dirty(True)

    def _on_save_rom(self) -> None:
        if self.rom is None:
            return

        try:
            if self.current_species_id is not None and self.current_stats is not None:
                self.editor_form.apply_to_stats(self.current_stats)
                self.rom.write_base_stats(self.current_species_id, self.current_stats)
            self.rom.save(create_backup=True)
        except Exception as exc:
            QMessageBox.critical(self, t("error.save_rom.title"), str(exc))
            return

        self._mark_dirty(False)
        bak_path = Path(f"{self.rom.path}.bak")
        QMessageBox.information(
            self,
            t("dialog.saved.title"),
            t("dialog.saved.body", rom_path=self.rom.path, bak_path=bak_path),
        )

    def _mark_dirty(self, dirty: bool) -> None:
        self.dirty = dirty
        title = t("app.title")
        if dirty:
            title = f"{title} *"
        self.setWindowTitle(title)

    def _confirm_discard_changes(self) -> bool:
        reply = QMessageBox.question(
            self,
            t("dialog.discard.title"),
            t("dialog.discard.body"),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        return reply == QMessageBox.Yes

    def closeEvent(self, event) -> None:  # type: ignore[override]
        if self.dirty and not self._confirm_discard_changes():
            event.ignore()
            return
        watcher = getattr(self, "_theme_watcher", None)
        if watcher is not None:
            watcher.stop()
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    initial_theme = os.environ.get("OEP_THEME", "auto")
    apply_theme(app, initial_theme)

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())