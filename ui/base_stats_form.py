from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.base_stats import BaseStats
from ui.constants import GEN3_COLORS, GEN3_TYPES


class BaseStatsForm(QWidget):
    changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._loading = False
        self._build_ui()

    def _build_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        panel = QVBoxLayout(content)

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
        panel.addWidget(stats_box)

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
        panel.addWidget(combat_box)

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
        panel.addWidget(ev_box)

        # 4. Objetos equipados
        items_box = QGroupBox("Objetos equipados")
        items_form = QFormLayout(items_box)

        self.spin_item1 = self._make_spinbox(0, 65535)
        self.spin_item2 = self._make_spinbox(0, 65535)

        items_form.addRow("Objeto común (ID):", self.spin_item1)
        items_form.addRow("Objeto raro (ID):", self.spin_item2)
        panel.addWidget(items_box)

        # 5. Crianza, XP y sprite
        misc_box = QGroupBox("Crianza, XP y sprite")
        misc_form = QFormLayout(misc_box)

        self.combo_growth = QComboBox()
        self.combo_growth.setEnabled(False)
        self.combo_growth.currentIndexChanged.connect(self._emit_changed)

        self.spin_gender_ratio = self._make_spinbox(0, 255)
        self.spin_egg_cycles = self._make_spinbox(0, 255)
        self.spin_friendship = self._make_spinbox(0, 255)
        self.spin_egg_group1 = self._make_spinbox(0, 255)
        self.spin_egg_group2 = self._make_spinbox(0, 255)
        self.spin_safari_flee = self._make_spinbox(0, 255)

        self.combo_color = self._make_id_combo(GEN3_COLORS)
        self.chk_no_flip = QCheckBox("No voltear sprite (no_flip)")
        self.chk_no_flip.setEnabled(False)
        self.chk_no_flip.stateChanged.connect(self._emit_changed)

        misc_form.addRow("Curva XP (growth_rate):", self.combo_growth)
        misc_form.addRow("Ratio género:", self.spin_gender_ratio)
        misc_form.addRow("Ciclos huevo:", self.spin_egg_cycles)
        misc_form.addRow("Amistad base:", self.spin_friendship)
        misc_form.addRow("Grupo huevo 1:", self.spin_egg_group1)
        misc_form.addRow("Grupo huevo 2:", self.spin_egg_group2)
        misc_form.addRow("Huida Safari:", self.spin_safari_flee)
        misc_form.addRow("Color Pokédex:", self.combo_color)
        misc_form.addRow("", self.chk_no_flip)
        panel.addWidget(misc_box)

        panel.addStretch(1)
        scroll.setWidget(content)
        root_layout.addWidget(scroll)

    def _make_spinbox(self, minimum: int, maximum: int) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(minimum, maximum)
        spin.setEnabled(False)
        spin.valueChanged.connect(self._emit_changed)
        return spin

    def _make_id_combo(self, entries: list[tuple[int, str]]) -> QComboBox:
        combo = QComboBox()
        for entry_id, label in entries:
            combo.addItem(f"0x{entry_id:02X} — {label}", userData=entry_id)
        combo.setEnabled(False)
        combo.currentIndexChanged.connect(self._emit_changed)
        return combo

    def _emit_changed(self, _value: object = None) -> None:
        if not self._loading:
            self.changed.emit()

    def set_max_species_id(self, max_id: int) -> None:
        self.spin_species_id.setMaximum(max(0, max_id))

    def set_growth_rates(self, growth_rates: dict[int, str]) -> None:
        self._loading = True
        self.combo_growth.blockSignals(True)
        self.combo_growth.clear()
        for rate_id, label in sorted(growth_rates.items()):
            self.combo_growth.addItem(f"{rate_id} — {label}", userData=rate_id)
        self.combo_growth.blockSignals(False)
        self._loading = False

    def set_editors_enabled(self, enabled: bool) -> None:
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

    def load_stats(self, species_id: int, name: str, stats: BaseStats) -> None:
        self._loading = True
        self.set_editors_enabled(True)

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

        self._loading = False

    def apply_to_stats(self, stats: BaseStats) -> None:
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