from __future__ import annotations

from pathlib import Path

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