GEN3_CHARMAP = {
    0x00: " ",
    0xFF: "",
    # Mayúsculas A-Z: 0xBB..0xD4
    **{0xBB + i: chr(ord("A") + i) for i in range(26)},
    # Minúsculas a-z: 0xD5..0xEE
    **{0xD5 + i: chr(ord("a") + i) for i in range(26)},
}

BULBASAUR_NAME_SIG = bytes.fromhex("BC CF C6 BC BB CD BB CF CC FF")
SPECIES_NAME_SIZE = 11  # 10 caracteres + terminador 0xFF


def decode_gen3_text(raw: bytes) -> str:
    out = []
    for b in raw:
        if b == 0xFF:
            break
        out.append(GEN3_CHARMAP.get(b, "?"))
    return "".join(out).strip()