import shutil
from pathlib import Path

from core.base_stats import BaseStats
from core.profiles import RomProfile
from core.text_gen3 import BULBASAUR_NAME_SIG, SPECIES_NAME_SIZE, decode_gen3_text


class RomFile:
    def __init__(self, path: Path, profile: RomProfile):
        self.path = path
        self.profile = profile
        self.data = bytearray(path.read_bytes())
        self.original_size = len(self.data)
        self.base_stats_offset = self._resolve_base_stats_offset()
        self.species_names_offset = self._resolve_species_names_offset()

    def _resolve_base_stats_offset(self) -> int:
        if self.profile.base_stats_offset is not None:
            return self.profile.base_stats_offset

        pos = self.data.find(self.profile.bulbasaur_prefix)
        if pos == -1:
            raise ValueError(
                "No se encontró la firma de Bulbasaur en la ROM. "
                "Define 'base_stats_offset' manualmente en el perfil JSON."
            )
        return pos - (self.profile.bulbasaur_species_id * self.profile.base_stats_size)

    def _resolve_species_names_offset(self) -> int:
        pos = self.data.find(BULBASAUR_NAME_SIG)
        if pos == -1:
            raise ValueError("No se encontró la firma de nombres de Bulbasaur en la ROM.")
        return pos - (self.profile.bulbasaur_species_id * SPECIES_NAME_SIZE)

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
        raw = stats.to_bytes()
        self.data[off : off + self.profile.base_stats_size] = raw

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
            bak_path = self.path.with_suffix(self.path.suffix + ".bak")
            if not bak_path.exists():
                shutil.copy2(self.path, bak_path)

        self.path.write_bytes(self.data)