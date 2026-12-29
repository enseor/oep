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


@dataclass
class RomProfile:
    game_code: str
    name: str
    base_stats_size: int
    num_species: int
    base_stats_offset: Optional[int]
    bulbasaur_prefix: bytes
    bulbasaur_species_id: int
    growth_rates: Dict[int, str] = field(default_factory=lambda: dict(DEFAULT_GROWTH_RATES))

    @classmethod
    def from_json(cls, path: Path) -> "RomProfile":
        data = json.loads(path.read_text(encoding="utf-8"))
        sig = data["signatures"]
        raw_offset = data.get("base_stats_offset")
        raw_growth = data.get("growth_rates")

        if raw_growth:
            growth_rates = {int(k): v for k, v in raw_growth.items()}
        else:
            growth_rates = dict(DEFAULT_GROWTH_RATES)

        return cls(
            game_code=data["game_code"],
            name=data["name"],
            base_stats_size=data["base_stats_size"],
            num_species=data["num_species"],
            base_stats_offset=int(raw_offset, 16) if isinstance(raw_offset, str) else raw_offset,
            bulbasaur_prefix=bytes.fromhex(sig["bulbasaur_prefix_hex"]),
            bulbasaur_species_id=sig["bulbasaur_species_id"],
            growth_rates=growth_rates,
        )