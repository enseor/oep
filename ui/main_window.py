from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.base_stats import BaseStats
from core.profiles import RomProfile
from core.rom_io import RomFile

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_PROFILE_PATH = BASE_DIR / "data" / "profiles" / "bpes.json"


class MainWindow(QMainWindow):
    def __init__(self, profile_path: Path = DEFAULT_PROFILE_PATH) -> None:
        super().__init__()
        self.setWindowTitle("OEP — Editor Pokémon Gen 3")
        self.resize(960, 580)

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

        # Barra superior: cargar ROM, guardar y resumen de offsets
        top_bar = QHBoxLayout()
        self.btn_open = QPushButton("Abrir ROM (.gba)")
        self.btn_open.clicked.connect(self._on_open_rom)

        self.btn_save = QPushButton("Guardar (con .bak)")
        self.btn_save.setEnabled(False)
        self.btn_save.clicked.connect(self._on_save_rom)

        self.lbl_rom_info = QLabel("Sin ROM cargada")
        self.lbl_rom_info.setTextInteractionFlags(Qt.TextSelectableByMouse)

        top_bar.addWidget(self.btn_open)
        top_bar.addWidget(self.btn_save)
        top_bar.addWidget(self.lbl_rom_info, stretch=1)
        main_layout.addLayout(top_bar)

        # Cuerpo principal: lista filtrable a la izquierda + editor a la derecha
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

        right_panel = QVBoxLayout()
        editor_box = QGroupBox("Base Stats")
        form = QFormLayout(editor_box)

        self.lbl_species_title = QLabel("—")

        self.spin_species_id = QSpinBox()
        self.spin_species_id.setRange(0, 999)
        self.spin_species_id.setReadOnly(True)
        self.spin_species_id.setButtonSymbols(QSpinBox.NoButtons)

        self.spin_hp = self._make_stat_spinbox()
        self.spin_atk = self._make_stat_spinbox()
        self.spin_def = self._make_stat_spinbox()
        self.spin_sp_atk = self._make_stat_spinbox()
        self.spin_sp_def = self._make_stat_spinbox()
        self.spin_speed = self._make_stat_spinbox()

        self.combo_growth = QComboBox()
        self.combo_growth.setEnabled(False)
        self.combo_growth.currentIndexChanged.connect(self._on_growth_changed)

        form.addRow("Especie:", self.lbl_species_title)
        form.addRow("ID interno:", self.spin_species_id)
        form.addRow("HP base:", self.spin_hp)
        form.addRow("Ataque base:", self.spin_atk)
        form.addRow("Defensa base:", self.spin_def)
        form.addRow("Atq. Especial:", self.spin_sp_atk)
        form.addRow("Def. Especial:", self.spin_sp_def)
        form.addRow("Velocidad:", self.spin_speed)
        form.addRow("Curva XP (growth_rate):", self.combo_growth)

        right_panel.addWidget(editor_box)
        right_panel.addStretch(1)
        body.addLayout(right_panel, stretch=3)

        main_layout.addLayout(body)
        self.statusBar().showMessage("Listo. Carga una ROM BPES para empezar.")

    def _make_stat_spinbox(self) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(0, 255)
        spin.setEnabled(False)
        spin.valueChanged.connect(self._on_stat_changed)
        return spin

    def _load_profile(self) -> None:
        if not self.profile_path.exists():
            self.statusBar().showMessage(f"Perfil no encontrado: {self.profile_path}")
            return

        self.profile = RomProfile.from_json(self.profile_path)
        self.spin_species_id.setMaximum(max(0, self.profile.num_species - 1))

        self.combo_growth.blockSignals(True)
        self.combo_growth.clear()
        for rate_id, label in sorted(self.profile.growth_rates.items()):
            self.combo_growth.addItem(f"{rate_id} — {label}", userData=rate_id)
        self.combo_growth.blockSignals(False)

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

        if self.profile is None:
            QMessageBox.critical(self, "Error", "No hay un perfil de ROM cargado.")
            return

        try:
            rom = RomFile(Path(file_path), self.profile)
        except Exception as exc:
            QMessageBox.critical(self, "Error al abrir ROM", str(exc))
            return

        self.rom = rom
        self.dirty = False
        self.btn_save.setEnabled(True)

        self.lbl_rom_info.setText(
            f"{Path(file_path).name} | "
            f"BaseStats: 0x{rom.base_stats_offset:X} | "
            f"Nombres: 0x{rom.species_names_offset:X}"
        )
        self._populate_species_list()
        self.statusBar().showMessage(f"ROM cargada ({len(self.species_entries)} especies).")

    def _populate_species_list(self) -> None:
        if self.rom is None or self.profile is None:
            return

        self.species_entries = []
        for species_id in range(self.profile.num_species):
            name = self.rom.read_species_name(species_id) or "(vacío)"
            self.species_entries.append((species_id, name))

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

        self.lbl_species_title.setText(name)
        self.spin_species_id.setValue(species_id)

        stat_map = [
            (self.spin_hp, stats.hp),
            (self.spin_atk, stats.attack),
            (self.spin_def, stats.defense),
            (self.spin_sp_atk, stats.sp_attack),
            (self.spin_sp_def, stats.sp_defense),
            (self.spin_speed, stats.speed),
        ]
        for spin, value in stat_map:
            spin.setEnabled(True)
            spin.blockSignals(True)
            spin.setValue(value)
            spin.blockSignals(False)

        self.combo_growth.setEnabled(True)
        self.combo_growth.blockSignals(True)
        idx = self.combo_growth.findData(stats.growth_rate)
        self.combo_growth.setCurrentIndex(max(idx, 0))
        self.combo_growth.blockSignals(False)

    def _on_stat_changed(self, _value: int) -> None:
        if self.rom is None or self.current_species_id is None or self.current_stats is None:
            return

        self.current_stats.hp = self.spin_hp.value()
        self.current_stats.attack = self.spin_atk.value()
        self.current_stats.defense = self.spin_def.value()
        self.current_stats.sp_attack = self.spin_sp_atk.value()
        self.current_stats.sp_defense = self.spin_sp_def.value()
        self.current_stats.speed = self.spin_speed.value()

        self.rom.write_base_stats(self.current_species_id, self.current_stats)
        self._mark_dirty(True)
        self.statusBar().showMessage(
            f"Stats modificados en ID {self.current_species_id} (sin guardar)."
        )

    def _on_growth_changed(self, _index: int) -> None:
        if self.rom is None or self.current_species_id is None or self.current_stats is None:
            return

        new_rate = self.combo_growth.currentData()
        if new_rate is None or int(new_rate) == self.current_stats.growth_rate:
            return

        self.current_stats.growth_rate = int(new_rate)
        self.rom.write_base_stats(self.current_species_id, self.current_stats)
        self._mark_dirty(True)
        self.statusBar().showMessage(
            f"Cambio pendiente en ID {self.current_species_id}: growth_rate={new_rate}"
        )

    def _on_save_rom(self) -> None:
        if self.rom is None:
            return

        try:
            self.rom.save(create_backup=True)
        except Exception as exc:
            QMessageBox.critical(self, "Error al guardar", str(exc))
            return

        self._mark_dirty(False)
        bak_path = self.rom.path.with_suffix(self.rom.path.suffix + ".bak")
        self.statusBar().showMessage(f"Guardado OK. Backup: {bak_path.name}")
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