from __future__ import annotations

import json
from pathlib import Path

I18N_DIR = Path(__file__).resolve().parent.parent / "data" / "i18n"
SUPPORTED_LANGS = ("es", "en", "fr", "it", "de")


def load_strings(lang: str = "es") -> dict[str, object]:
    code = lang.strip().lower()
    if code not in SUPPORTED_LANGS:
        code = "es"

    path = I18N_DIR / f"{code}.json"
    if not path.exists():
        path = I18N_DIR / "es.json"

    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def lang_from_profile_path(profile_path: Path) -> str:
    parent = profile_path.parent.name.lower()
    return parent if parent in SUPPORTED_LANGS else "es"