import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional


@dataclass
class RomProfile:
    game_code: str
    name: str
    base_stats_size: int
    num_species: int
    base_stats_offset: Optional[int]
    bulbasaur_prefix: bytes
    bulbasaur_species_id: int
    growth_rates: Dict[int, str]

    @classmethod
    def from_json(cls, path: Path) -> "RomProfile":
        data = json.loads(path.read_text(encoding="utf-8"))
        sig = data["signatures"]
        raw_offset = data.get("base_stats_offset")

        return cls(
            game_code=data["game_code"],
            name=data["name"],
            base_stats_size=data["base_stats_size"],
            num_species=data["num_species"],
            base_stats_offset=int(raw_offset, 16) if isinstance(raw_offset, str) else raw_offset,
            bulbasaur_prefix=bytes.fromhex(sig["bulbasaur_prefix_hex"]),
            bulbasaur_species_id=sig["bulbasaur_species_id"],
            growth_rates={int(k): v for k, v in data["growth_rates"].items()},
        )