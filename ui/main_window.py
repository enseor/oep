from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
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
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.base_stats import BaseStats
from core.profiles import RomProfile
from core.rom_io import RomFile
from ui.base_stats_form import BaseStatsForm
from ui.constants import BASE_DIR, DEFAULT_PROFILE_PATH


class MainWindow(QMainWindow):
    def __init__(self, profile_path: Path = DEFAULT_PROFILE_PATH) -> None:
        super().__init__()
        self.setWindowTitle("OEP — Otro Editor Pokémon")
        self.resize(1080, 680)

        self.profile_path = profile_path
        self.profile: RomProfile | None = None
        self.rom: RomFile | None = None
        self.species_entries: list[tuple[int, str]] = []
        self.current_species_id: int | None = None
        self.current_stats: BaseStats | None = None
        self.dirty = False

        self._build_ui()
        self._load_profile()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        main_layout = QVBoxLayout(root)

        top_bar = QHBoxLayout()
        self.btn_open = QPushButton("Cargar .gba")
        self.btn_open.clicked.connect(self._on_open_rom)

        self.btn_save = QPushButton("Guardar")
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self._on_save_rom)

        self.lbl_rom_info = QLabel("Sin ROM cargada")
        self.lbl_rom_info.setTextInteractionFlags(Qt.TextSelectableByMouse)

        top_bar.addWidget(self.btn_open)
        top_bar.addWidget(self.btn_save)
        top_bar.addWidget(self.lbl_rom_info, stretch=1)
        main_layout.addLayout(top_bar)

        body = QHBoxLayout()

        left_panel = QVBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por nombre o ID (ej. Nincada, 301)...")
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

    def _load_profile(self) -> None:
        if not self.profile_path.exists():
            return

        self.profile = RomProfile.from_json(self.profile_path)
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

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar ROM de Pokémon Gen 3",
            str(BASE_DIR),
            "ROM GBA (*.gba);;Todos los archivos (*)",
        )
        if not file_path:
            return

        rom_path = Path(file_path)

        try:
            with rom_path.open("rb") as f:
                header = f.read(0xB0)
        except Exception as exc:
            QMessageBox.critical(self, "Error al leer cabecera", str(exc))
            return

        if len(header) < 0xB0:
            QMessageBox.critical(self, "ROM inválida", "La cabecera GBA es demasiado corta.")
            return

        game_code = header[0xAC:0xB0].decode("ascii", errors="replace").strip()
        profile_path = self._find_profile_by_code(game_code)
        if profile_path is None:
            QMessageBox.warning(
                self,
                "Perfil no encontrado",
                f"No existe un JSON para el código '{game_code}' en data/profiles/.",
            )
            return

        try:
            profile = RomProfile.from_json(profile_path)
            if profile.game_code.strip().upper() != game_code.upper():
                QMessageBox.warning(
                    self,
                    "Código no coincide",
                    f"El perfil {profile_path.name} tiene '{profile.game_code}' y la ROM tiene '{game_code}'.",
                )
                return
            rom = RomFile(rom_path, profile)
        except Exception as exc:
            QMessageBox.critical(self, "Error al abrir ROM", str(exc))
            return

        self.profile_path = profile_path
        self.profile = profile
        self.rom = rom
        self.editor_form.set_max_species_id(profile.num_species - 1)
        self.editor_form.set_growth_rates(profile.growth_rates)
        self._mark_dirty(False)
        self.btn_save.setEnabled(True)

        self.lbl_rom_info.setText(
            f"{rom_path.name} [{game_code}] | "
            f"Perfil: {profile_path.parent.name}/{profile_path.name} | "
            f"BaseStats: 0x{rom.base_stats_offset:X} | "
            f"Nombres: 0x{rom.species_names_offset:X}"
        )
        self._populate_species_list()

    def _populate_species_list(self) -> None:
        if self.rom is None or self.profile is None:
            return

        self.species_entries = [
            (species_id, self.rom.read_species_name(species_id) or "(vacío)")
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
        name = dict(self.species_entries).get(species_id, "(desconocido)")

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
            QMessageBox.critical(self, "Error al guardar", str(exc))
            return

        self._mark_dirty(False)
        bak_path = self.rom.path.with_suffix(self.rom.path.suffix + ".bak")
        QMessageBox.information(
            self,
            "ROM guardada",
            f"Cambios escritos en:\n{self.rom.path}\n\nBackup:\n{bak_path}",
        )

    def _mark_dirty(self, dirty: bool) -> None:
        self.dirty = dirty
        title = "OEP — Editor Pokémon Gen 3"
        if dirty:
            title += " *"
        self.setWindowTitle(title)

    def _confirm_discard_changes(self) -> bool:
        reply = QMessageBox.question(
            self,
            "Cambios sin guardar",
            "Hay cambios en memoria sin guardar. ¿Quieres descartarlos?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        return reply == QMessageBox.Yes

    def closeEvent(self, event) -> None:  # type: ignore[override]
        if self.dirty and not self._confirm_discard_changes():
            event.ignore()
            return
        event.accept()


def main() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())