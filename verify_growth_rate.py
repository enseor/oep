import shutil
import tempfile
from pathlib import Path

from core.profiles import RomProfile
from core.rom_io import RomFile

BASE_DIR = Path(__file__).resolve().parent
ORIGINAL_ROM = BASE_DIR / "esmeralda_es.gba"  # Cambia a la ruta real de tu ROM
PROFILE_PATH = BASE_DIR / "data/profiles/bpes.json"

FAST_GROWTH_RATE = 4  # 4 = Rápido (800.000 XP)
GROWTH_RATE_OFFSET_IN_STRUCT = 0x13  # Byte de curva de XP dentro de los 28 bytes


def main() -> None:
    print("Iniciando verificación de growth_rate...", flush=True)

    if not ORIGINAL_ROM.exists():
        raise FileNotFoundError(f"No se encontró la ROM en: {ORIGINAL_ROM}")
    if not PROFILE_PATH.exists():
        raise FileNotFoundError(f"No se encontró el perfil en: {PROFILE_PATH}")

    profile = RomProfile.from_json(PROFILE_PATH)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_rom_path = Path(tmpdir) / "test_nincada.gba"
        shutil.copy2(ORIGINAL_ROM, tmp_rom_path)

        rom = RomFile(tmp_rom_path, profile)
        print(f"BaseStats en: 0x{rom.base_stats_offset:X}", flush=True)
        print(f"Nombres en:    0x{rom.species_names_offset:X}", flush=True)

        nincada_id = rom.find_species_by_name("NINCADA")
        print(f"Nincada encontrado en ID interno: {nincada_id}", flush=True)

        before = rom.read_base_stats(nincada_id)
        before_bytes = before.to_bytes()
        original_size = rom.original_size

        print(
            f"Antes -> Nincada (ID {nincada_id}): "
            f"growth_rate={before.growth_rate} ({profile.growth_rates.get(before.growth_rate)})",
            flush=True,
        )

        before.growth_rate = FAST_GROWTH_RATE
        rom.write_base_stats(nincada_id, before)
        rom.save(create_backup=True)

        bak_path = tmp_rom_path.with_suffix(tmp_rom_path.suffix + ".bak")
        reloaded = RomFile(tmp_rom_path, profile)
        after = reloaded.read_base_stats(nincada_id)
        after_bytes = after.to_bytes()

        assert tmp_rom_path.stat().st_size == original_size, "El tamaño del .gba cambió"
        assert bak_path.exists(), "No se creó el archivo .bak"
        assert after.growth_rate == FAST_GROWTH_RATE, "No persistió growth_rate=4"

        diff_offsets = [
            i for i, (a, b) in enumerate(zip(before_bytes, after_bytes)) if a != b
        ]
        assert diff_offsets == [GROWTH_RATE_OFFSET_IN_STRUCT], (
            f"Se modificaron bytes inesperados: {diff_offsets}"
        )

        print(
            f"Después -> Nincada (ID {nincada_id}): "
            f"growth_rate={after.growth_rate} ({profile.growth_rates.get(after.growth_rate)})",
            flush=True,
        )
        print(
            f"OK: tamaño intacto ({original_size} bytes), .bak creado y solo cambió "
            f"+0x{GROWTH_RATE_OFFSET_IN_STRUCT:X}.",
            flush=True,
        )


if __name__ == "__main__":
    main()