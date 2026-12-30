from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from core.profiles import RomProfile
from core.rom_io import RomFile

ROMS_DIR = BASE_DIR / "roms"
PROFILES_DIR = BASE_DIR / "data" / "profiles"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Escanea offsets de ROMs de Gen 3 y opcionalmente actualiza los perfiles JSON."
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Escribe base_stats_offset y species_names_offset en los JSON detectados.",
    )
    parser.add_argument(
        "--drop-signatures",
        action="store_true",
        help="Elimina la clave 'signatures' al escribir (requiere --write).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if not ROMS_DIR.exists():
        print(f"No existe la carpeta de ROMs: {ROMS_DIR}")
        return

    profiles_by_code = {
        p.stem.upper(): p for p in PROFILES_DIR.rglob("*.json")
    }

    roms = sorted(ROMS_DIR.glob("*.gba"))
    if not roms:
        print(f"No se encontraron archivos .gba en {ROMS_DIR}")
        return

    updated = 0
    for rom_path in roms:
        header = rom_path.read_bytes()[:0xB0]
        if len(header) < 0xB0:
            print(f"[SKIP] {rom_path.name}: cabecera incompleta")
            continue

        code = header[0xAC:0xB0].decode("ascii", errors="replace").strip().upper()
        prof_path = profiles_by_code.get(code)
        if not prof_path:
            print(f"[MISS] {rom_path.name} ({code}): sin perfil JSON")
            continue

        try:
            profile = RomProfile.from_json(prof_path)
            rom = RomFile(rom_path, profile)
        except Exception as exc:
            print(f"[ERR ] {rom_path.name} ({code}): {exc}")
            continue

        name_1 = rom.read_species_name(1)
        name_2 = rom.read_species_name(2)
        print(
            f"[OK  ] {rom_path.name} ({code}) -> {prof_path.relative_to(BASE_DIR)}\n"
            f"       base_stats_offset:    {rom.base_stats_offset} (0x{rom.base_stats_offset:X})\n"
            f"       species_names_offset: {rom.species_names_offset} (0x{rom.species_names_offset:X})\n"
            f"       muestra nombres:      1={name_1!r}, 2={name_2!r}"
        )

        if args.write:
            raw_data = json.loads(prof_path.read_text(encoding="utf-8"))
            raw_data["base_stats_offset"] = rom.base_stats_offset
            raw_data["species_names_offset"] = rom.species_names_offset
            if args.drop_signatures:
                raw_data.pop("signatures", None)

            prof_path.write_text(
                json.dumps(raw_data, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            updated += 1

    if args.write:
        print(f"\nActualizados {updated} perfiles JSON.")


if __name__ == "__main__":
    main()