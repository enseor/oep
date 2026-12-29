# OEP — Otro Editor Pokémon

Editor open-source y multiplataforma en Python + **PySide6** para ROMs de Pokémon de 3.ª generación (Rubí, Zafiro, Esmeralda, Rojo Fuego y Verde Hoja en español e inglés), usando detección dinámica por firmas en lugar de depender exclusivamente de offsets fijos.

![Ventana principal de OEP](assets/oep.png)

## Estado actual

- Detección dinámica de tablas de `BaseStats` (por firma de Bulbasaur) y nombres de especies (11 bytes codificados con `GEN3_CHARMAP`).
- Soporte de perfiles organizados por idioma en `data/profiles/es/` (`AXVS`, `AXPS`, `BPES`, `BPRS`, `BPGS`) y `data/profiles/en/` (`AXVE`, `AXPE`, `BPEE`, `BPRE`, `BPGE`), con `growth_rates` por defecto en `RomProfile` para mantener los JSON limpios.
- Búsqueda por nombre o ID interno (por ejemplo, **Nincada** en el ID `301`).
- Interfaz en PySide6 con panel scrolleable y edición completa de `BaseStats`:
  - **Identidad y Stats base:** `HP`, `Ataque`, `Defensa`, `Atq. Especial`, `Def. Especial`, `Velocidad`.
  - **Combate:** `Tipo 1`, `Tipo 2`, `Habilidad 1`, `Habilidad 2`, ratio de captura y experiencia base.
  - **EV Yields:** `0–3` por cada estadística.
  - **Objetos equipados:** objeto común y raro (ID).
  - **Crianza, XP y sprite:** `growth_rate`, ratio de género, ciclos de huevo, amistad base, grupos huevo, huida Safari, color de Pokédex y flag `no_flip`.
- Guardado *round-trip* con verificación de tamaño intacto y copia de seguridad automática (`.bak`).

## Estructura del proyecto

```text
OEP/
├── assets/
│   └── oep.png
├── core/
│   ├── base_stats.py
│   ├── profiles.py
│   ├── rom_io.py
│   └── text_gen3.py
├── data/
│   └── profiles/
│       ├── en/
│       │   ├── axpe.json
│       │   ├── axve.json
│       │   ├── bpee.json
│       │   ├── bpge.json
│       │   └── bpre.json
│       └── es/
│           ├── axps.json
│           ├── axvs.json
│           ├── bpes.json
│           ├── bpgs.json
│           └── bprs.json
├── ui/
│   └── main_window.py
├── pyproject.toml
└── README.md