import shutil
from pathlib import Path
from core.base_stats import BaseStats
from core.profiles import RomProfile


class RomFile:
    def __init__(self, path: Path, profile: RomProfile):
        self.path = path
        self.profile = profile
        self.data = bytearray(path.read_bytes())
        self.original_size = len(self.data)
        self.base_stats_offset = self._resolve_base_stats_offset()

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

    def save(self, create_backup: bool = True) -> None:
        if len(self.data) != self.original_size:
            raise RuntimeError("Abortado: el tamaño de la ROM ha cambiado.")

        if create_backup:
            bak_path = self.path.with_suffix(self.path.suffix + ".bak")
            if not bak_path.exists():
                shutil.copy2(self.path, bak_path)

        self.path.write_bytes(self.data)