from __future__ import annotations

import json
from pathlib import Path

I18N_DIR = Path(__file__).resolve().parent.parent / "data" / "i18n"
SUPPORTED_LANGS = ("es", "en", "fr", "it", "de")

_DEFAULT_LANG = "es"
_CURRENT_LANG = _DEFAULT_LANG
_STRINGS_CACHE: dict[str, dict[str, str]] = {}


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


def _flatten_dict(data: dict[str, object], prefix: str = "") -> dict[str, str]:
    flat: dict[str, str] = {}
    for k, v in data.items():
        key = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            flat.update(_flatten_dict(v, key))
        elif isinstance(v, str):
            flat[key] = v
    return flat


def _get_catalog(lang: str) -> dict[str, str]:
    norm = (lang or _DEFAULT_LANG).strip().lower().split("-")[0].split("_")[0]
    if norm not in SUPPORTED_LANGS:
        norm = _DEFAULT_LANG

    cached = _STRINGS_CACHE.get(norm)
    if cached is not None:
        return cached

    raw = load_strings(norm)
    flat = _flatten_dict(raw) if isinstance(raw, dict) else {}
    _STRINGS_CACHE[norm] = flat
    return flat


def set_locale(lang: str) -> str:
    global _CURRENT_LANG
    norm = (lang or _DEFAULT_LANG).strip().lower().split("-")[0].split("_")[0]
    _CURRENT_LANG = norm if norm in SUPPORTED_LANGS else _DEFAULT_LANG
    _get_catalog(_CURRENT_LANG)
    return _CURRENT_LANG


def get_locale() -> str:
    return _CURRENT_LANG


def t(key: str, **kwargs: object) -> str:
    catalog = _get_catalog(_CURRENT_LANG)
    fallback = _get_catalog(_DEFAULT_LANG) if _CURRENT_LANG != _DEFAULT_LANG else {}
    template = catalog.get(key) or fallback.get(key) or key
    if not kwargs:
        return template
    try:
        return template.format(**kwargs)
    except (KeyError, ValueError):
        return template