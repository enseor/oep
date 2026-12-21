from pathlib import Path
from core.profiles import RomProfile
from core.rom_io import RomFile

profile = RomProfile.from_json(Path("data/profiles/bpes.json"))
rom = RomFile(Path("esmeralda_es.gba"), profile)

print(f"Tabla de Base Stats detectada en: 0x{rom.base_stats_offset:X}")

# Ejemplo: leer Bulbasaur (ID 1)
bulbasaur = rom.read_base_stats(1)
print("HP:", bulbasaur.hp, "| Curva XP:", bulbasaur.growth_rate)