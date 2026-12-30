from __future__ import annotations

import shutil
from pathlib import Path

from core.base_stats import BaseStats
from core.profiles import RomProfile
from core.text_gen3 import (
    BULBASAUR_NAME_SIG,
    SPECIES_NAME_SIGNATURES,
    SPECIES_NAME_SIZE,
    decode_gen3_text,
    encode_gen3_text,
)

VALID_GEN3_TYPES = set(range(0x00, 0x12))
VALID_GROWTH_RATES = set(range(0, 6))


class RomFile:
    def __init__(self, path: Path, profile: RomProfile):
        self.path = path
        self.profile = profile
        self.data = bytearray(path.read_bytes())
        self.original_size = len(self.data)
        self.species_names_offset = self._resolve_species_names_offset()
        self.base_stats_offset = self._resolve_base_stats_offset()

    def _candidate_name_signatures(self) -> list[bytes]:
        sigs: list[bytes] = []

        raw_sigs = getattr(self.profile, "species_name_signatures", None) or []
        for item in raw_sigs:
            if isinstance(item, bytes):
                sigs.append(item)
            elif isinstance(item, str):
                sigs.append(bytes.fromhex(item))

        sigs.extend(SPECIES_NAME_SIGNATURES)
        sigs.append(BULBASAUR_NAME_SIG)

        # Respaldo por capitalización (por si algún dump/hack usa Title Case)
        for name in ("Bulbasaur", "Bulbizarre", "Bisasam"):
            try:
                sigs.append(encode_gen3_text(name))
            except ValueError:
                pass

        seen: set[bytes] = set()
        unique: list[bytes] = []
        for s in sigs:
            if s and s not in seen:
                seen.add(s)
                unique.append(s)
        return unique

    def _resolve_species_names_offset(self) -> int:
        explicit = getattr(self.profile, "species_names_offset", None)
        if explicit is not None:
            offset = int(explicit)
            total_len = self.profile.num_species * SPECIES_NAME_SIZE
            if 0 <= offset and offset + total_len <= len(self.data):
                return offset
            raise ValueError(f"species_names_offset fuera de rango: 0x{offset:X}")

        species_id = getattr(self.profile, "bulbasaur_species_id", 1)
        total_len = self.profile.num_species * SPECIES_NAME_SIZE
        for sig in self._candidate_name_signatures():
            pos = self.data.find(sig)
            if pos != -1:
                offset = pos - (species_id * SPECIES_NAME_SIZE)
                if offset >= 0 and offset + total_len <= len(self.data):
                    return offset

        game_code = getattr(self.profile, "game_code", "UNKNOWN")
        raise ValueError(
            f"No se encontró la tabla de nombres de especies para el perfil '{game_code}' "
            "(ni en EN/ES/IT ni en FR/DE). Define 'species_names_offset' o firmas de nombre "
            "en el perfil JSON."
        )

    def _looks_like_base_stats_table(self, table_offset: int) -> bool:
        size = self.profile.base_stats_size
        count = self.profile.num_species
        total_len = size * count
        if table_offset < 0 or table_offset + total_len > len(self.data):
            return False

        # ID 0 suele ser todo ceros
        if any(self.data[table_offset : table_offset + size]):
            return False

        sample_end = min(count, 21)
        valid_entries = 0
        hp_positive = 0
        for species_id in range(1, sample_end):
            off = table_offset + species_id * size
            chunk = bytes(self.data[off : off + size])
            try:
                stats = BaseStats.from_bytes(chunk)
            except Exception:
                continue

            if stats.type1 in VALID_GEN3_TYPES and stats.type2 in VALID_GEN3_TYPES:
                if stats.growth_rate in VALID_GROWTH_RATES:
                    valid_entries += 1
                    hp = getattr(stats, "hp", getattr(stats, "base_hp", 0))
                    if hp > 0:
                        hp_positive += 1

        needed = max(1, (sample_end - 1) // 2)
        return valid_entries >= needed and hp_positive >= max(1, needed // 2)

    def _scan_base_stats_offset(self) -> int | None:
        size = self.profile.base_stats_size
        zero_block = b"\x00" * size
        pos = 0
        while True:
            idx = self.data.find(zero_block, pos)
            if idx == -1:
                return None
            if idx % 4 == 0 and self._looks_like_base_stats_table(idx):
                return idx
            pos = idx + 4

    def _resolve_base_stats_offset(self) -> int:
        if self.profile.base_stats_offset is not None:
            return self.profile.base_stats_offset

        prefix = getattr(self.profile, "bulbasaur_prefix", None)
        if prefix:
            pos = self.data.find(prefix)
            if pos != -1:
                return pos - (self.profile.bulbasaur_species_id * self.profile.base_stats_size)

        scanned = self._scan_base_stats_offset()
        if scanned is not None:
            return scanned

        game_code = getattr(self.profile, "game_code", "UNKNOWN")
        raise ValueError(
            f"No se encontró la firma de BaseStats en la ROM '{game_code}' "
            "(ni por prefijo ni por escaneo). Define 'base_stats_offset' manualmente "
            "en el perfil JSON."
        )

    def _species_offset(self, species_id: int) -> int:
        if not (0 <= species_id < self.profile.num_species):
            raise IndexError(f"ID de especie fuera de rango: {species_id}")
        return self.base_stats_offset + (species_id * self.profile.base_stats_size)

    def read_base_stats(self, species_id: int) -> BaseStats:
        off = self._species_offset(species_id)
        chunk = bytes(self.data[off : off + self.profile.base_stats_size])
        return BaseStats.from_bytes(chunk)

    def write_base_stats(self, species_id: int, stats: BaseStats) -> None:
        off = self._species_offset(species_id)
        size = self.profile.base_stats_size
        raw = stats.to_bytes()
        if len(raw) != size:
            raise ValueError(
                f"Tamaño de BaseStats inválido ({len(raw)} != {size}) para especie {species_id}"
            )
        self.data[off : off + size] = raw

    def read_species_name(self, species_id: int) -> str:
        if not (0 <= species_id < self.profile.num_species):
            raise IndexError(f"ID de especie fuera de rango: {species_id}")
        start = self.species_names_offset + (species_id * SPECIES_NAME_SIZE)
        return decode_gen3_text(bytes(self.data[start : start + SPECIES_NAME_SIZE]))

    def find_species_by_name(self, target_name: str) -> int:
        target = target_name.strip().upper()
        for species_id in range(self.profile.num_species):
            if self.read_species_name(species_id).upper() == target:
                return species_id
        raise ValueError(f"No se encontró ninguna especie llamada '{target_name}'.")

    def save(self, create_backup: bool = True) -> None:
        if len(self.data) != self.original_size:
            raise RuntimeError("Abortado: el tamaño de la ROM ha cambiado.")

        if create_backup:
            bak_path = Path(f"{self.path}.bak")
            if not bak_path.exists():
                shutil.copy2(self.path, bak_path)

        self.path.write_bytes(self.data)