# 🧰 ReadmeCommands — Referencia rápida de comandos

Chuleta de comandos del repositorio. Para el contexto completo (hardware,
estructura, libros Excel, licencia…) consulta el [README](README.md).

**Índice**

- [Requisitos](#requisitos)
- [Sincronizar los Excel (modo asistido)](#sincronizar-los-excel-modo-asistido)
- [Sincronizar a mano (script)](#sincronizar-a-mano-script)
- [Ejemplos copiables](#ejemplos-copiables)
- [Actualizar el proyecto sin Git](#actualizar-el-proyecto-sin-git)
- [Hojas válidas para `--only`](#hojas-válidas-para---only)

---

## Requisitos

| | Windows | Linux / macOS |
|---|---|---|
| Intérprete | `python` | `python3` |
| Dependencia | `pip install openpyxl` | `python3 -m pip install openpyxl` |

---

## Sincronizar los Excel (modo asistido)

Lo normal: lanzarlo y responder a las preguntas. Te pregunta qué Excel
(o todos), qué hoja (o todas) y qué fila (o todas) quieres actualizar.

**Windows**

```bat
scripts\update_excell_all_files.bat
```

**Linux / macOS**

```bash
./scripts/update_excell_all_files.sh
```

Las preguntas son:

| Paso | Pregunta | Cómo se responde |
|---|---|---|
| 1 | ¿Qué Excel? | El número de la lista, o `A`/Enter para todos |
| 2 | ¿Qué hoja? | El número, o `A`/Enter para todas (solo si elegiste un Excel) |
| 3 | ¿Qué fila? | El número de fila, o Enter para todas (solo si elegiste una hoja) |
| 4 | ¿Empezar? | `S` guarda, `N` simulacro sin guardar, `Q` cancela |

El paso 2 muestra una tabla con dos columnas: la **hoja del Excel** y el
**`.mfproj` detectado** para esa hoja, indicando en el encabezado la carpeta que
se está procesando:

```
   nº   Hoja (pestaña Excel)   Fichero .mfproj detectado en PLANES_MSFS_2020
   --   --------------------   ---------------------------------------------
    1   Cessna-C172            Cessna-172.mfproj
    2   H125                   H125.mfproj
    3   TBM-930                TBM-930.mfproj
    4   Cessna-Caravan-208B    Cessna-Caravan.mfproj
    5   A320-FBW               A320-FBW.mfproj
    6   747-FBW                747-FBW.mfproj
```

> Si eliges "todos los Excel" o "todas las hojas", se actualiza todo y esas
> preguntas se saltan.
> Solo se listan las hojas que tienen un `.mfproj` asociado (las de
> documentación, como `Doc Funciones`, no aparecen).

Los lanzadores no tienen opciones: todo se elige respondiendo a las preguntas.
Para un simulacro (no guardar), responde `N` en el paso 4.

> En PowerShell, los `.bat` de la carpeta actual necesitan `.\` →
> `.\scripts\update_excell_all_files.bat`.
> Si un `.sh` ha perdido el permiso de ejecución: `chmod +x scripts/*.sh`.
> Devuelven código de salida ≠ 0 si algo falla.

---

## Sincronizar a mano (script)

Coteja los `.mfproj` de una carpeta con el libro Excel y actualiza las columnas
`ACTIVADO` y `MOBIFLIGHT COMMAND` de la hoja de cada avión.

Sin argumentos abre el **modo asistido**: pregunta qué Excel, qué hoja y qué fila
actualizar, y lo confirma antes de guardar (con opción de simulacro).

```bash
python scripts/update_excel_from_mfproj.py
```

Con argumentos se ejecuta sin preguntas:

```bash
python scripts/update_excel_from_mfproj.py <carpeta_mfproj> <fichero.xlsx> [opciones]
```

| Opción | Para qué sirve |
|---|---|
| `--only SHEET` | Procesa solo esa hoja (se puede repetir). El nombre debe coincidir **exacto** con la pestaña. |
| `--row N` | Procesa solo la fila `N` de Excel (requiere una sola hoja). |
| `-h`, `--help` | Muestra la ayuda. |

Notas rápidas:

- La carpeta de datos se deduce del año del nombre del Excel: `PLANES-MSFS-2020.xlsx` → `PLANES_MSFS_2020`.
- En la carpeta de `.mfproj` se ignoran los ficheros `old-*` y los nombres que contengan `.bak`.
- El script escribe **directamente** sobre el `.xlsx` (ya no genera copias `.bak`): el histórico de Git es la red de seguridad. Para ver antes qué cambiaría, usa el modo asistido y elige simulacro (`N`) en el paso 4.
- Si la carpeta o el `.xlsx` no existen, el script termina con error y no toca nada.

---

## Ejemplos copiables

```bash
# Modo asistido (preguntas; en el paso 4 puedes pedir simulacro)
python scripts/update_excel_from_mfproj.py

# 2020 · todos los aviones
python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2020" PLANES-MSFS-2020.xlsx

# 2024 · todos los aviones
python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2024" PLANES-MSFS-2024.xlsx

# Un solo avión
python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2020" PLANES-MSFS-2020.xlsx --only Cessna-C172

# Comprobar una sola fila (p. ej. la 44) del 747-FBW
python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2020" PLANES-MSFS-2020.xlsx --only 747-FBW --row 44

# Varias hojas concretas
python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2024" PLANES-MSFS-2024.xlsx --only TBM-930 --only A320-FBW
```

---

## Actualizar el proyecto sin Git

Descarga la última versión de la rama `main` de GitHub y reemplaza los archivos
del proyecto (no borra los adicionales). Antes de reemplazar, guarda copia del
archivo anterior. Pregunta `¿Quieres continuar? (S/N)`.

| | Windows | Linux / macOS |
|---|---|---|
| Comando | `scripts\git_download.bat` (doble clic) | `./scripts/git_download.sh` |
| Motor | `scripts/_git_download.ps1` (no se ejecuta directo) | el propio `.sh` |
| Necesita | PowerShell (viene con Windows) | `curl` o `wget`, y `unzip` o `python3` |
| Copia de seguridad | `%LOCALAPPDATA%\MobiFlightConfig\backups` | `~/.local/share/MobiFlightConfig/backups` (`XDG_DATA_HOME`) |

```bash
# Linux / macOS
./scripts/git_download.sh
```

---

## Hojas válidas para `--only`

El nombre debe ser el de la pestaña, y **no es el mismo en 2020 y 2024**.

| Libro (carpeta) | Hojas de avión aceptadas por `--only` |
|---|---|
| `PLANES-MSFS-2020.xlsx` (`PLANES_MSFS_2020`) | `Cessna-C172`, `H125`, `TBM-930`, `Cessna-Caravan-208B`, `A320-FBW`, `747-FBW` |
| `PLANES-MSFS-2024.xlsx` (`PLANES_MSFS_2024`) | `Cessna-172`, `Cessna-Caravan-208B`, `TBM-930`, `A320-FBW` |

> Ojo con la diferencia: `Cessna-C172` en 2020 frente a `Cessna-172` en 2024.
> Las hojas que no son de avión (p. ej. `Doc Funciones`) se ignoran.

---

¿Dudas de qué hace cada fichero? Consulta la sección
[📂 Estructura del repositorio](README.md#-estructura-del-repositorio) y
[🔄 Script de sincronización](README.md#-script-de-sincronización) del README.
