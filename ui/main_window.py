from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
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
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.base_stats import BaseStats
from core.profiles import RomProfile
from core.rom_io import RomFile

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_PROFILE_PATH = BASE_DIR / "data" / "profiles" / "es" / "bpes.json"

GEN3_TYPES: list[tuple[int, str]] = [
    (0x00, "Normal"),
    (0x01, "Lucha"),
    (0x02, "Volador"),
    (0x03, "Veneno"),
    (0x04, "Tierra"),
    (0x05, "Roca"),
    (0x06, "Bicho"),
    (0x07, "Fantasma"),
    (0x08, "Acero"),
    (0x09, "???"),
    (0x0A, "Fuego"),
    (0x0B, "Agua"),
    (0x0C, "Planta"),
    (0x0D, "Eléctrico"),
    (0x0E, "Psíquico"),
    (0x0F, "Hielo"),
    (0x10, "Dragón"),
    (0x11, "Siniestro"),
]

GEN3_COLORS: list[tuple[int, str]] = [
    (0, "Rojo"),
    (1, "Azul"),
    (2, "Amarillo"),
    (3, "Verde"),
    (4, "Negro"),
    (5, "Marrón"),
    (6, "Morado"),
    (7, "Gris"),
    (8, "Blanco"),
    (9, "Rosa"),
]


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
        self._loading_species = False
        self.dirty = False

        self._build_ui()
        self._load_profile()

    def _build_ui(self) -> None:
        root = QWidget()
        self.setCentralWidget(root)
        main_layout = QVBoxLayout(root)

        # Barra superior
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

        # Cuerpo principal: lista a la izquierda + formulario scrolleable a la derecha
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

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_content = QWidget()
        right_panel = QVBoxLayout(scroll_content)

        # 1. Identidad y Base Stats
        stats_box = QGroupBox("Identidad y Base Stats")
        stats_form = QFormLayout(stats_box)

        self.lbl_species_title = QLabel("—")
        self.spin_species_id = QSpinBox()
        self.spin_species_id.setRange(0, 999)
        self.spin_species_id.setReadOnly(True)
        self.spin_species_id.setButtonSymbols(QSpinBox.NoButtons)

        self.spin_hp = self._make_spinbox(0, 255)
        self.spin_atk = self._make_spinbox(0, 255)
        self.spin_def = self._make_spinbox(0, 255)
        self.spin_sp_atk = self._make_spinbox(0, 255)
        self.spin_sp_def = self._make_spinbox(0, 255)
        self.spin_speed = self._make_spinbox(0, 255)

        stats_form.addRow("Especie:", self.lbl_species_title)
        stats_form.addRow("ID interno:", self.spin_species_id)
        stats_form.addRow("HP base:", self.spin_hp)
        stats_form.addRow("Ataque base:", self.spin_atk)
        stats_form.addRow("Defensa base:", self.spin_def)
        stats_form.addRow("Atq. Especial:", self.spin_sp_atk)
        stats_form.addRow("Def. Especial:", self.spin_sp_def)
        stats_form.addRow("Velocidad:", self.spin_speed)
        right_panel.addWidget(stats_box)

        # 2. Combate, tipos y habilidades
        combat_box = QGroupBox("Combate, tipos y habilidades")
        combat_form = QFormLayout(combat_box)

        self.combo_type1 = self._make_id_combo(GEN3_TYPES)
        self.combo_type2 = self._make_id_combo(GEN3_TYPES)
        self.spin_ability1 = self._make_spinbox(0, 255)
        self.spin_ability2 = self._make_spinbox(0, 255)
        self.spin_catch_rate = self._make_spinbox(0, 255)
        self.spin_exp_yield = self._make_spinbox(0, 255)

        combat_form.addRow("Tipo 1:", self.combo_type1)
        combat_form.addRow("Tipo 2:", self.combo_type2)
        combat_form.addRow("Habilidad 1 (ID):", self.spin_ability1)
        combat_form.addRow("Habilidad 2 (ID):", self.spin_ability2)
        combat_form.addRow("Ratio captura:", self.spin_catch_rate)
        combat_form.addRow("EXP base:", self.spin_exp_yield)
        right_panel.addWidget(combat_box)

        # 3. EV Yields
        ev_box = QGroupBox("EV Yields (0–3 por stat)")
        ev_form = QFormLayout(ev_box)

        self.spin_ev_hp = self._make_spinbox(0, 3)
        self.spin_ev_atk = self._make_spinbox(0, 3)
        self.spin_ev_def = self._make_spinbox(0, 3)
        self.spin_ev_sp_atk = self._make_spinbox(0, 3)
        self.spin_ev_sp_def = self._make_spinbox(0, 3)
        self.spin_ev_speed = self._make_spinbox(0, 3)

        ev_form.addRow("EV HP:", self.spin_ev_hp)
        ev_form.addRow("EV Ataque:", self.spin_ev_atk)
        ev_form.addRow("EV Defensa:", self.spin_ev_def)
        ev_form.addRow("EV Atq. Esp.:", self.spin_ev_sp_atk)
        ev_form.addRow("EV Def. Esp.:", self.spin_ev_sp_def)
        ev_form.addRow("EV Velocidad:", self.spin_ev_speed)
        right_panel.addWidget(ev_box)

        # 4. Objetos equipados
        items_box = QGroupBox("Objetos equipados")
        items_form = QFormLayout(items_box)

        self.spin_item1 = self._make_spinbox(0, 65535)
        self.spin_item2 = self._make_spinbox(0, 65535)

        items_form.addRow("Objeto común (ID):", self.spin_item1)
        items_form.addRow("Objeto raro (ID):", self.spin_item2)
        right_panel.addWidget(items_box)

        # 5. Crianza, XP y sprite
        misc_box = QGroupBox("Crianza, XP y sprite")
        misc_form = QFormLayout(misc_box)

        self.combo_growth = QComboBox()
        self.combo_growth.setEnabled(False)
        self.combo_growth.currentIndexChanged.connect(self._on_any_field_changed)

        self.spin_gender_ratio = self._make_spinbox(0, 255)
        self.spin_egg_cycles = self._make_spinbox(0, 255)
        self.spin_friendship = self._make_spinbox(0, 255)
        self.spin_egg_group1 = self._make_spinbox(0, 255)
        self.spin_egg_group2 = self._make_spinbox(0, 255)
        self.spin_safari_flee = self._make_spinbox(0, 255)

        self.combo_color = self._make_id_combo(GEN3_COLORS)
        self.chk_no_flip = QCheckBox("No voltear sprite (no_flip)")
        self.chk_no_flip.setEnabled(False)
        self.chk_no_flip.stateChanged.connect(self._on_any_field_changed)

        misc_form.addRow("Curva XP (growth_rate):", self.combo_growth)
        misc_form.addRow("Ratio género:", self.spin_gender_ratio)
        misc_form.addRow("Ciclos huevo:", self.spin_egg_cycles)
        misc_form.addRow("Amistad base:", self.spin_friendship)
        misc_form.addRow("Grupo huevo 1:", self.spin_egg_group1)
        misc_form.addRow("Grupo huevo 2:", self.spin_egg_group2)
        misc_form.addRow("Huida Safari:", self.spin_safari_flee)
        misc_form.addRow("Color Pokédex:", self.combo_color)
        misc_form.addRow("", self.chk_no_flip)
        right_panel.addWidget(misc_box)

        right_panel.addStretch(1)
        scroll.setWidget(scroll_content)
        body.addWidget(scroll, stretch=3)

        main_layout.addLayout(body)
        self.statusBar().showMessage("Listo. Carga una ROM BPES para empezar.")

    def _make_spinbox(self, minimum: int, maximum: int) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(minimum, maximum)
        spin.setEnabled(False)
        spin.valueChanged.connect(self._on_any_field_changed)
        return spin

    def _make_id_combo(self, entries: list[tuple[int, str]]) -> QComboBox:
        combo = QComboBox()
        for entry_id, label in entries:
            combo.addItem(f"0x{entry_id:02X} — {label}", userData=entry_id)
        combo.setEnabled(False)
        combo.currentIndexChanged.connect(self._on_any_field_changed)
        return combo

    def _set_all_editors_enabled(self, enabled: bool) -> None:
        widgets = [
            self.spin_hp,
            self.spin_atk,
            self.spin_def,
            self.spin_sp_atk,
            self.spin_sp_def,
            self.spin_speed,
            self.combo_type1,
            self.combo_type2,
            self.spin_ability1,
            self.spin_ability2,
            self.spin_catch_rate,
            self.spin_exp_yield,
            self.spin_ev_hp,
            self.spin_ev_atk,
            self.spin_ev_def,
            self.spin_ev_sp_atk,
            self.spin_ev_sp_def,
            self.spin_ev_speed,
            self.spin_item1,
            self.spin_item2,
            self.combo_growth,
            self.spin_gender_ratio,
            self.spin_egg_cycles,
            self.spin_friendship,
            self.spin_egg_group1,
            self.spin_egg_group2,
            self.spin_safari_flee,
            self.combo_color,
            self.chk_no_flip,
        ]
        for w in widgets:
            w.setEnabled(enabled)

    def _set_combo_by_data(self, combo: QComboBox, value: int) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)
        else:
            combo.addItem(f"0x{value:02X} — (ID)", userData=value)
            combo.setCurrentIndex(combo.count() - 1)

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
        self.dirty = False
        self.btn_save.setEnabled(True)

        self.lbl_rom_info.setText(
            f"{rom_path.name} [{game_code}] | "
            f"Perfil: {profile_path.parent.name}/{profile_path.name} | "
            f"BaseStats: 0x{rom.base_stats_offset:X} | "
            f"Nombres: 0x{rom.species_names_offset:X}"
        )
        self._populate_species_list()
        self.statusBar().showMessage(
            f"ROM cargada ({len(self.species_entries)} especies) con {profile_path.relative_to(BASE_DIR)}."
        )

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

        self._loading_species = True
        self._set_all_editors_enabled(True)

        self.lbl_species_title.setText(name)
        self.spin_species_id.setValue(species_id)

        self.spin_hp.setValue(stats.hp)
        self.spin_atk.setValue(stats.attack)
        self.spin_def.setValue(stats.defense)
        self.spin_sp_atk.setValue(stats.sp_attack)
        self.spin_sp_def.setValue(stats.sp_defense)
        self.spin_speed.setValue(stats.speed)

        self._set_combo_by_data(self.combo_type1, stats.type1)
        self._set_combo_by_data(self.combo_type2, stats.type2)
        self.spin_ability1.setValue(getattr(stats, "ability1", 0))
        self.spin_ability2.setValue(getattr(stats, "ability2", 0))
        self.spin_catch_rate.setValue(getattr(stats, "catch_rate", 0))
        self.spin_exp_yield.setValue(getattr(stats, "exp_yield", 0))

        ev_raw = getattr(stats, "ev_yield_raw", 0)
        self.spin_ev_hp.setValue(getattr(stats, "ev_hp", ev_raw & 0x3))
        self.spin_ev_atk.setValue(getattr(stats, "ev_attack", (ev_raw >> 2) & 0x3))
        self.spin_ev_def.setValue(getattr(stats, "ev_defense", (ev_raw >> 4) & 0x3))
        self.spin_ev_sp_atk.setValue(getattr(stats, "ev_sp_attack", (ev_raw >> 8) & 0x3))
        self.spin_ev_sp_def.setValue(getattr(stats, "ev_sp_defense", (ev_raw >> 10) & 0x3))
        self.spin_ev_speed.setValue(getattr(stats, "ev_speed", (ev_raw >> 6) & 0x3))

        self.spin_item1.setValue(getattr(stats, "item1", 0))
        self.spin_item2.setValue(getattr(stats, "item2", 0))

        self._set_combo_by_data(self.combo_growth, stats.growth_rate)
        self.spin_gender_ratio.setValue(getattr(stats, "gender_ratio", 0))
        self.spin_egg_cycles.setValue(getattr(stats, "egg_cycles", 0))
        self.spin_friendship.setValue(getattr(stats, "friendship", 0))
        self.spin_egg_group1.setValue(getattr(stats, "egg_group1", 0))
        self.spin_egg_group2.setValue(getattr(stats, "egg_group2", 0))
        self.spin_safari_flee.setValue(getattr(stats, "safari_flee_rate", 0))

        color_flags = getattr(stats, "color_flags", 0)
        self._set_combo_by_data(self.combo_color, getattr(stats, "body_color", color_flags & 0x7F))
        self.chk_no_flip.setChecked(bool(getattr(stats, "no_flip", color_flags & 0x80)))

        self._loading_species = False

    def _on_any_field_changed(self, _value: object = None) -> None:
        if (
            self._loading_species
            or self.rom is None
            or self.current_species_id is None
            or self.current_stats is None
        ):
            return

        stats = self.current_stats
        stats.hp = self.spin_hp.value()
        stats.attack = self.spin_atk.value()
        stats.defense = self.spin_def.value()
        stats.sp_attack = self.spin_sp_atk.value()
        stats.sp_defense = self.spin_sp_def.value()
        stats.speed = self.spin_speed.value()

        stats.type1 = int(self.combo_type1.currentData())
        stats.type2 = int(self.combo_type2.currentData())
        if hasattr(stats, "ability1"):
            stats.ability1 = self.spin_ability1.value()
        if hasattr(stats, "ability2"):
            stats.ability2 = self.spin_ability2.value()
        if hasattr(stats, "catch_rate"):
            stats.catch_rate = self.spin_catch_rate.value()
        if hasattr(stats, "exp_yield"):
            stats.exp_yield = self.spin_exp_yield.value()

        if hasattr(stats, "set_ev_yields"):
            stats.set_ev_yields(
                hp=self.spin_ev_hp.value(),
                attack=self.spin_ev_atk.value(),
                defense=self.spin_ev_def.value(),
                speed=self.spin_ev_speed.value(),
                sp_attack=self.spin_ev_sp_atk.value(),
                sp_defense=self.spin_ev_sp_def.value(),
            )

        if hasattr(stats, "item1"):
            stats.item1 = self.spin_item1.value()
        if hasattr(stats, "item2"):
            stats.item2 = self.spin_item2.value()

        growth_data = self.combo_growth.currentData()
        if growth_data is not None:
            stats.growth_rate = int(growth_data)

        if hasattr(stats, "gender_ratio"):
            stats.gender_ratio = self.spin_gender_ratio.value()
        if hasattr(stats, "egg_cycles"):
            stats.egg_cycles = self.spin_egg_cycles.value()
        if hasattr(stats, "friendship"):
            stats.friendship = self.spin_friendship.value()
        if hasattr(stats, "egg_group1"):
            stats.egg_group1 = self.spin_egg_group1.value()
        if hasattr(stats, "egg_group2"):
            stats.egg_group2 = self.spin_egg_group2.value()
        if hasattr(stats, "safari_flee_rate"):
            stats.safari_flee_rate = self.spin_safari_flee.value()

        color_data = self.combo_color.currentData()
        if color_data is not None and hasattr(stats, "body_color"):
            stats.body_color = int(color_data)
        if hasattr(stats, "no_flip"):
            stats.no_flip = self.chk_no_flip.isChecked()

        self.rom.write_base_stats(self.current_species_id, stats)
        self._mark_dirty(True)
        self.statusBar().showMessage(
            f"Cambios en memoria para ID {self.current_species_id} (sin guardar)."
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