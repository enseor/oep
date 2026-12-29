from __future__ import annotations

GEN3_CHARMAP: dict[int, str] = {
    0x00: " ",
    0xFF: "",
    # Mayúsculas A-Z: 0xBB..0xD4
    **{0xBB + i: chr(ord("A") + i) for i in range(26)},
    # Minúsculas a-z: 0xD5..0xEE
    **{0xD5 + i: chr(ord("a") + i) for i in range(26)},
}

_REVERSE_CHARMAP: dict[str, int] = {
    ch: code for code, ch in GEN3_CHARMAP.items() if len(ch) == 1
}

SPECIES_NAME_SIZE = 11  # 10 caracteres + terminador 0xFF


def decode_gen3_text(raw: bytes) -> str:
    out: list[str] = []
    for b in raw:
        if b == 0xFF:
            break
        out.append(GEN3_CHARMAP.get(b, "?"))
    return "".join(out).strip()


def encode_gen3_text(text: str, *, pad_to: int | None = None, terminate: bool = True) -> bytes:
    encoded = bytearray()
    for ch in text:
        code = _REVERSE_CHARMAP.get(ch)
        if code is None:
            code = _REVERSE_CHARMAP.get(ch.upper())
        if code is None:
            code = _REVERSE_CHARMAP.get(ch.lower())
        if code is None:
            raise ValueError(f"Carácter no soportado en GEN3_CHARMAP: {ch!r}")
        encoded.append(code)

    if terminate:
        encoded.append(0xFF)

    if pad_to is not None:
        if len(encoded) > pad_to:
            raise ValueError(f"Texto demasiado largo ({len(encoded)} > {pad_to})")
        encoded.extend([0xFF] * (pad_to - len(encoded)))

    return bytes(encoded)


BULBASAUR_NAME_SIG = encode_gen3_text("BULBASAUR")

SPECIES_NAME_SIGNATURES: tuple[bytes, ...] = (
    BULBASAUR_NAME_SIG,              # EN / ES / IT
    encode_gen3_text("BULBIZARRE"),  # FR
    encode_gen3_text("BISASAM"),     # DE
)