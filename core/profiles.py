import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional

DEFAULT_GROWTH_RATES: Dict[int, str] = {
    0: "Medio rápido (1.000.000 XP)",
    1: "Errático (600.000 XP)",
    2: "Fluctuante (1.640.000 XP)",
    3: "Medio lento (1.059.860 XP)",
    4: "Rápido (800.000 XP)",
    5: "Lento (1.250.000 XP)",
}


def _parse_offset(value: object) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        return int(text, 16) if text.lower().startswith("0x") else int(text)
    raise ValueError(f"Offset inválido en perfil JSON: {value!r}")


@dataclass
class RomProfile:
    game_code: str
    name: str
    base_stats_size: int
    num_species: int
    base_stats_offset: Optional[int] = None
    species_names_offset: Optional[int] = None
    bulbasaur_prefix: Optional[bytes] = None
    bulbasaur_species_id: int = 1
    growth_rates: Dict[int, str] = field(default_factory=lambda: dict(DEFAULT_GROWTH_RATES))

    @classmethod
    def from_json(cls, path: Path) -> "RomProfile":
        data = json.loads(path.read_text(encoding="utf-8"))
        sig = data.get("signatures") or {}

        raw_prefix_hex = sig.get("bulbasaur_prefix_hex") or data.get("bulbasaur_prefix_hex")
        bulbasaur_prefix = bytes.fromhex(raw_prefix_hex) if raw_prefix_hex else None

        bulbasaur_species_id = int(
            sig.get("bulbasaur_species_id", data.get("bulbasaur_species_id", 1))
        )

        raw_growth = data.get("growth_rates")
        if raw_growth:
            growth_rates = {int(k): v for k, v in raw_growth.items()}
        else:
            growth_rates = dict(DEFAULT_GROWTH_RATES)

        return cls(
            game_code=data["game_code"],
            name=data["name"],
            base_stats_size=int(data["base_stats_size"]),
            num_species=int(data["num_species"]),
            base_stats_offset=_parse_offset(data.get("base_stats_offset")),
            species_names_offset=_parse_offset(data.get("species_names_offset")),
            bulbasaur_prefix=bulbasaur_prefix,
            bulbasaur_species_id=bulbasaur_species_id,
            growth_rates=growth_rates,
        )