import struct
from dataclasses import dataclass

# Struct de 28 bytes (little-endian) para Gen 3:
# B = unsigned char (1 byte), H = unsigned short (2 bytes)
BASE_STATS_STRUCT = struct.Struct("<BBBBBBBBBBHHHBBBBBBBBBBH")
BASE_STATS_SIZE = BASE_STATS_STRUCT.size  # 28


@dataclass
class BaseStats:
    hp: int
    attack: int
    defense: int
    speed: int
    sp_attack: int
    sp_defense: int
    type1: int
    type2: int
    catch_rate: int
    exp_yield: int
    ev_yield: int           # 2 bytes (bitfield)
    item1: int              # 2 bytes
    item2: int              # 2 bytes
    gender_ratio: int
    egg_cycles: int
    friendship: int
    growth_rate: int        # Byte +0x13 (0..5)
    egg_group1: int
    egg_group2: int
    ability1: int
    ability2: int
    safari_zone_flee_rate: int
    body_color_no_flip: int
    padding: int = 0        # 2 bytes finales (o reserva según struct)

    @classmethod
    def from_bytes(cls, data: bytes) -> "BaseStats":
        if len(data) != BASE_STATS_SIZE:
            raise ValueError(f"Se esperaban {BASE_STATS_SIZE} bytes, recibidos {len(data)}")
        unpacked = BASE_STATS_STRUCT.unpack(data)
        return cls(*unpacked)

    def to_bytes(self) -> bytes:
        if not (0 <= self.growth_rate <= 5):
            raise ValueError(f"Curva de XP fuera de rango (0-5): {self.growth_rate}")
        return BASE_STATS_STRUCT.pack(
            self.hp,
            self.attack,
            self.defense,
            self.speed,
            self.sp_attack,
            self.sp_defense,
            self.type1,
            self.type2,
            self.catch_rate,
            self.exp_yield,
            self.ev_yield,
            self.item1,
            self.item2,
            self.gender_ratio,
            self.egg_cycles,
            self.friendship,
            self.growth_rate,
            self.egg_group1,
            self.egg_group2,
            self.ability1,
            self.ability2,
            self.safari_zone_flee_rate,
            self.body_color_no_flip,
            self.padding,
        )