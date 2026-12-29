from __future__ import annotations
import struct
from dataclasses import dataclass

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
    ev_yield_raw: int
    item1: int
    item2: int
    gender_ratio: int
    egg_cycles: int
    friendship: int
    growth_rate: int
    egg_group1: int
    egg_group2: int
    ability1: int
    ability2: int
    safari_flee_rate: int
    color_flags: int
    padding: int = 0

    @property
    def ev_hp(self) -> int:
        return self.ev_yield_raw & 0x3

    @property
    def ev_attack(self) -> int:
        return (self.ev_yield_raw >> 2) & 0x3

    @property
    def ev_defense(self) -> int:
        return (self.ev_yield_raw >> 4) & 0x3

    @property
    def ev_speed(self) -> int:
        return (self.ev_yield_raw >> 6) & 0x3

    @property
    def ev_sp_attack(self) -> int:
        return (self.ev_yield_raw >> 8) & 0x3

    @property
    def ev_sp_defense(self) -> int:
        return (self.ev_yield_raw >> 10) & 0x3

    def set_ev_yields(
        self,
        hp: int,
        attack: int,
        defense: int,
        speed: int,
        sp_attack: int,
        sp_defense: int,
    ) -> None:
        reserved = self.ev_yield_raw & 0xF000
        self.ev_yield_raw = (
            reserved
            | (hp & 0x3)
            | ((attack & 0x3) << 2)
            | ((defense & 0x3) << 4)
            | ((speed & 0x3) << 6)
            | ((sp_attack & 0x3) << 8)
            | ((sp_defense & 0x3) << 10)
        )

    @property
    def body_color(self) -> int:
        return self.color_flags & 0x7F

    @body_color.setter
    def body_color(self, value: int) -> None:
        self.color_flags = (self.color_flags & 0x80) | (value & 0x7F)

    @property
    def no_flip(self) -> bool:
        return bool(self.color_flags & 0x80)

    @no_flip.setter
    def no_flip(self, value: bool) -> None:
        if value:
            self.color_flags |= 0x80
        else:
            self.color_flags &= ~0x80

    @classmethod
    def from_bytes(cls, data: bytes) -> "BaseStats":
        values = BASE_STATS_STRUCT.unpack(data)
        return cls(*values)

    def to_bytes(self) -> bytes:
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
            self.ev_yield_raw,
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
            self.safari_flee_rate,
            self.color_flags,
            self.padding,
        )