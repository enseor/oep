# OEP — Otro Editor Pokémon

Editor open-source y multiplataforma en Python + **PySide6** para modificar todos los campos de `BaseStats` en ROMs de Pokémon de 3.ª generación (Rubí, Zafiro, Esmeralda, Rojo Fuego y Verde Hoja en español e inglés), mediante detección dinámica por firmas desde la cabecera de la ROM.

![Ventana principal de OEP](assets/oep.png)

## Qué puedes editar

- **Estadísticas base:** HP, Ataque, Defensa, Ataque Especial, Defensa Especial y Velocidad.
- **Combate y habilidades:** Tipo 1, Tipo 2, Habilidad 1, Habilidad 2, ratio de captura y experiencia base.
- **EV yields:** reparto de 0 a 3 puntos de esfuerzo por estadística.
- **Objetos equipados:** objeto común y objeto raro por ID.
- **Crianza, crecimiento y sprite:** curva de experiencia (`growth_rate`), ratio de género, ciclos de huevo, amistad base, grupos huevo, huida en Safari, color de Pokédex y flag `no_flip`.

## Compatibilidad y carga

- Detección automática del perfil según el código de juego en la cabecera GBA (`0xAC:0xB0`), cubriendo ediciones en español (`AXVS`, `AXPS`, `BPES`, `BPRS`, `BPGS`) e inglés (`AXVE`, `AXPE`, `BPEE`, `BPRE`, `BPGE`).
- Localización dinámica de la tabla de `BaseStats` mediante la firma de Bulbasaur y lectura de nombres de especies con `GEN3_CHARMAP`.
- Búsqueda instantánea por nombre o ID interno, con panel desplazable para acceder a todos los campos sin saturar la ventana.
- Guardado seguro con verificación de integridad del archivo y copia de seguridad automática (`.bak`).

## Instalación y ejecución

### Entorno aislado y comando `oep` (Linux)

```bash
cd /home/usuario/Descargas/OEP
python3 -m venv ~/.venvs/oep
~/.venvs/oep/bin/pip install --upgrade pip
~/.venvs/oep/bin/pip install -e .
mkdir -p ~/.local/bin
ln -sf ~/.venvs/oep/bin/oep ~/.local/bin/oep

# Con ~/.local/bin en tu PATH, ejecuta desde cualquier directorio:
oep
```


# OEP — Otro Editor Pokémon

Open-source, cross-platform Python + **PySide6** editor for modifying every field of `BaseStats` in Generation 3 Pokémon ROMs (Ruby, Sapphire, Emerald, FireRed, and LeafGreen in Spanish and English), using dynamic signature detection from the ROM header.

![OEP main window](assets/oep.png)

## What You Can Edit

- **Base stats:** HP, Attack, Defense, Special Attack, Special Defense, and Speed.
- **Combat and abilities:** Type 1, Type 2, Ability 1, Ability 2, catch rate, and base experience yield.
- **EV yields:** effort value distribution from 0 to 3 per stat.
- **Held items:** common and rare item IDs.
- **Breeding, growth, and sprite:** experience curve (`growth_rate`), gender ratio, egg cycles, base friendship, egg groups, Safari Zone flee rate, Pokédex color, and the `no_flip` flag.

## Compatibility and Loading

- Automatic profile detection from the GBA header game code (`0xAC:0xB0`), covering Spanish (`AXVS`, `AXPS`, `BPES`, `BPRS`, `BPGS`) and English (`AXVE`, `AXPE`, `BPEE`, `BPRE`, `BPGE`) releases.
- Dynamic `BaseStats` table lookup via the Bulbasaur signature and species name decoding with `GEN3_CHARMAP`.
- Instant search by name or internal ID, paired with a scrollable editor panel so every field stays accessible without crowding the window.
- Safe saving with file-size integrity verification and automatic `.bak` backups.

## Installation and Usage

### Isolated Environment and `oep` Command (Linux)

```bash
cd /home/usuario/Descargas/OEP
python3 -m venv ~/.venvs/oep
~/.venvs/oep/bin/pip install --upgrade pip
~/.venvs/oep/bin/pip install -e .
mkdir -p ~/.local/bin
ln -sf ~/.venvs/oep/bin/oep ~/.local/bin/oep

# Once ~/.local/bin is in your PATH, run from any directory:
oep
```