# OEP — Editor Pokémon Gen 3

Editor open-source y multiplataforma en Python + **PySide6** para ROMs de Pokémon de 3.ª generación (enfocado en perfiles como **BPES**), usando detección dinámica por firmas en lugar de depender exclusivamente de offsets fijos.

![Ventana principal de OEP](assets/oep.png)

## Estado actual

- Detección dinámica de tablas de `BaseStats` (structs de 28 bytes) y nombres de especies (11 bytes codificados con `GEN3_CHARMAP`).
- Búsqueda por nombre o ID interno (por ejemplo, **Nincada** en el ID `301`).
- Interfaz en PySide6 con buscador, lista filtrable de especies y edición de los 6 stats base (`HP`, `Ataque`, `Defensa`, `Atq. Especial`, `Def. Especial`, `Velocidad`) más `growth_rate`.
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
│       └── bpes.json
├── ui/
│   └── main_window.py
├── verify_growth_rate.py
├── pyproject.toml
└── README.md
```

## Instalación y ejecución

### Entorno aislado + comando global `oep` (recomendado en Linux)

```bash
cd /home/usuario/Descargas/OEP
python3 -m venv ~/.venvs/oep
~/.venvs/oep/bin/pip install --upgrade pip
~/.venvs/oep/bin/pip install -e .
mkdir -p ~/.local/bin
ln -sf ~/.venvs/oep/bin/oep ~/.local/bin/oep
```

Una vez que `~/.local/bin` esté en tu `PATH`, ejecuta desde cualquier carpeta:

```bash
oep
```

### Ejecución directa desde el repo

```bash
PYTHONPATH=. python -m ui.main_window
```

### Prueba de integridad (sin UI)

```bash
python /home/usuario/Descargas/OEP/verify_growth_rate.py
```

## Seguridad y backups

Trabaja siempre sobre copias de tus ROMs. Al guardar, se genera un archivo `.bak` junto al `.gba` y se aborta la escritura si cambia el tamaño original de la ROM.