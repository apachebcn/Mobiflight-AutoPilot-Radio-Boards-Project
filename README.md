# MobiFlight Configs — Paneles de Cabina para MSFS

Colección de configuración de **hardware de cabina casero (home cockpit)** para
**Microsoft Flight Simulator 2020 y 2024**, construida sobre
[MobiFlight](https://www.mobiflight.com/) y placas **Arduino Mega 2560**.

El repositorio reúne dos cosas:

1. **Los ficheros de configuración de MobiFlight** (`.mfmc` / `.mfproj`) que
   enlazan cada botón, encoder, LED y display con las variables y eventos del
   simulador.
2. **Un libro Excel de documentación** por versión del simulador
   (`PLANES-MSFS-2020.xlsx`, `PLANES-MSFS-2024.xlsx`) que describe, avión por
   avión, qué control hace qué, y **un script en Python** que mantiene ese Excel
   sincronizado automáticamente con los `.mfproj`.

---

## ✈️ Aviones soportados

| Avión | MSFS 2020 | MSFS 2024 |
|---|:---:|:---:|
| Cessna 172 (Asobo) | ✅ | ✅ |
| Cessna Caravan 208B | ✅ | — |
| Airbus H125 | ✅ | — |
| Daher TBM 930 | ✅ | ✅ |
| FlyByWire A320neo | ✅ | ✅ |
| Boeing 747 | ✅ | — |

Cada avión tiene su propia hoja en el libro Excel. Los marcados con ✅ disponen
además de su `.mfproj` (con los controles mapeados) en la carpeta del simulador:
[`PLANES_MSFS_2020/`](PLANES_MSFS_2020) o [`PLANES_MSFS_2024/`](PLANES_MSFS_2024).

---

## 🧩 Hardware

Los paneles están documentados en la carpeta [`CONFIGS PLACAS/`](CONFIGS%20PLACAS).
Todos usan **Arduino Mega 2560** con firmware de MobiFlight.

### Panel AUTOPILOT + Radio
`CONFIG-Autopilot.mfmc`

- Encoders y pulsadores para: **Speed, Altitud, Heading, VS, Nav, Baro, AP,
  AutoThrottle, Parking Brake, Reverse, Gears, Flaps, Spoilers y Trim**
  (rudder / elevator / aileron).
- Luces de aviso (Caution / Warning) y luces Nav / Beacon / Taxi / Strobe / Land.
- **Matriz MAX7219** de displays de 7 segmentos.
- **Registro de desplazamiento 74HC595** para LEDs.
- **PWM por pin** para control de brillo.

### Panel RADIO
`CONFIG-Radio.mfmc`

- Encoders y pulsadores para **COM, NAV, ADF y Squawk (transponder)**.
- Dos módulos **MAX7219** + un display **TM1637**.
- Encoders dedicados de brillo (MAX7219 / LEDs / 1637).
- Registro **74HC595** para LEDs de estado.

### Sketches de prueba
Dentro de [`CONFIGS PLACAS/*/sketchs-test/`](CONFIGS%20PLACAS) hay sketches
Arduino (`.ino`) sueltos para validar el hardware de forma aislada
(`leds`, `leds_bright`, `max7219`, `disp_1619`).

---

## 📂 Estructura del repositorio

```
MobiFlightConfigs/
├── PLANES_MSFS_2020/              # Proyectos .mfproj para MSFS 2020
├── PLANES_MSFS_2024/              # Proyectos .mfproj para MSFS 2024
├── CONFIGS PLACAS/                # Placas: .mfmc y sketches de prueba
│   ├── CONFIG-AUTOPILOT/          # Config del panel Autopilot + Radio
│   │   ├── CONFIG-Autopilot.mfmc  # Pines, encoders, MAX7219, 74HC595 (XML)
│   │   └── sketchs-test/          # Sketches Arduino de prueba
│   └── CONFIG-RADIO/              # Config del panel Radio
│       ├── CONFIG-Radio.mfmc      # Pines, encoders, MAX7219, TM1637, 74HC595 (XML)
│       └── sketchs-test/          # Sketches Arduino de prueba
├── Hardware/                      # Renders de las PCB y documentación del hardware
│   └── PLANES-MSFS-Hardware.xlsx  # Hoja 'Hardware': dispositivos y pines
├── PLANES-MSFS-2020.xlsx          # Documentación Excel (2020)
├── PLANES-MSFS-2024.xlsx          # Documentación Excel (2024)
└── scripts/                       # Herramientas de mantenimiento
    ├── update_excel_from_mfproj.py  # Script de sincronización
    ├── update_excell_all_files.bat  # Lanzador Windows (Excel)
    ├── update_excell_all_files.sh   # Lanzador Linux/macOS (Excel)
    ├── git_download.bat             # Lanzador Windows (actualizar proyecto)
    ├── git_download.sh              # Lanzador Linux/macOS (actualizar proyecto)
    └── _git_download.ps1            # Motor PowerShell del actualizador
```

### Tipos de fichero

| Extensión | Qué es |
|---|---|
| `.mfmc` | Configuración de placa MobiFlight (XML): define pines, encoders, botones, LEDs, MAX7219, 74HC595… |
| `.mfproj` | Proyecto MobiFlight (JSON): asigna cada control a una variable / evento de SimConnect de MSFS. |
| `.xlsx` | Documentación: una hoja por avión (+ hoja `Doc Funciones`). El hardware se documenta aparte, en `Hardware/PLANES-MSFS-Hardware.xlsx`. |
| `.ino` | Sketch Arduino de prueba de hardware. |

---

## 📊 Los libros Excel

Cada libro de aviones (`PLANES-MSFS-2020.xlsx` / `PLANES-MSFS-2024.xlsx`)
contiene:

- **Una hoja por avión**, con una fila por control. Columnas principales:

  | Col | Contenido |
  |---|---|
  | A | `ARDUINO MEGA BOARD NAME` — controlador / placa |
  | B | Grupo funcional (AP, RADIO, …) |
  | C | `MOBIFLIGHT CONFIG NAME` — nombre del item en el `.mfproj` |
  | D | Referencia (etiqueta física del panel) |
  | E | `ACTIVADO` — estado (SÍ / NO / SÍ, pero sin comando / NO, pero con comando) |
  | F | `REVISION` |
  | G | `MOBIFLIGHT COMMAND` — comando / variable asignada |

- **Hoja `Doc Funciones`** — índice de funciones por dispositivo.

Las filas anómalas (desajustes entre el Excel y el `.mfproj`) se resaltan
automáticamente **en rojo**.

El hardware se documenta en un libro aparte,
`Hardware/PLANES-MSFS-Hardware.xlsx`:

- **Hoja `Hardware`** — un dispositivo por fila, con las columnas
  `ARDUINO MEGA BOARD NAME`, grupo, `MOBIFLIGHT HARDWARE NAME`,
  **`Arduino Pin`**, `MOBIFLIGHT CONFIG NAME`, `Type` y `Referencia`. La columna
  `Arduino Pin` indica el pin (o pines) Arduino del `.mfmc` asociado a cada
  fila, emparejando por `MOBIFLIGHT CONFIG NAME` y, cuando hace falta, por
  `Referencia` (p. ej. para distinguir encoder izquierdo/derecho).

---

## 🔄 Script de sincronización

> 🧰 Referencia rápida de todos los comandos y ejemplos: [`ReadmeCommands.md`](ReadmeCommands.md).

`scripts/update_excel_from_mfproj.py` coteja los `.mfproj` de una carpeta con
el libro Excel y **actualiza las columnas `ACTIVADO` y `MOBIFLIGHT COMMAND`** de
la hoja de cada avión, emparejando cada fila con su item del `.mfproj` por el
nombre (`MOBIFLIGHT CONFIG NAME`).

> Los ficheros que empiezan por `old-` se ignoran siempre.

### Requisitos

- **Python 3** (`python` en Windows, `python3` en Linux/macOS)
- [`openpyxl`](https://pypi.org/project/openpyxl/)

```bash
pip install openpyxl
```

### Uso

La forma recomendada es el **modo asistido**: lánzalo sin argumentos y contesta a
las preguntas.

```bash
python scripts/update_excel_from_mfproj.py
```

| Paso | Pregunta | Cuándo se hace |
|---|---|---|
| 1 | ¿Qué Excel? | Siempre. Lista los `.xlsx` de la raíz con su carpeta de `.mfproj`, o "todos". |
| 2 | ¿Qué hoja? | Solo si elegiste **un** Excel concreto. Muestra una tabla de hojas con el `.mfproj` detectado para cada una (y en qué carpeta se busca), o "todas". |
| 3 | ¿Qué fila? | Solo si elegiste **una** hoja concreta. Enter = todas las filas. |
| 4 | Resumen y confirmación | `S` guarda, `N` simulacro (no guarda), `Q` cancela. |

> Si eliges "todos los Excel" o "todas las hojas", se actualiza todo y esas
> preguntas se saltan automáticamente.
> Solo se listan las hojas que tienen un `.mfproj` asociado (las de
> documentación, como `Doc Funciones`, no aparecen).

Modo automático (sin preguntas), indicando carpeta y Excel:

```bash
python scripts/update_excel_from_mfproj.py <carpeta_mfproj> <fichero.xlsx> [opciones]
```

**Opciones**

| Opción | Descripción |
|---|---|
| `--only SHEET` | Procesa solo la hoja indicada (repetible). |
| `--row N` | Procesa solo la fila `N` de Excel (requiere una sola hoja). |

**Ejemplos**

```bash
# Modo asistido (preguntas; en el paso 4 puedes pedir simulacro)
python scripts/update_excel_from_mfproj.py

# Actualizar todos los aviones del libro de 2020
python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2020" PLANES-MSFS-2020.xlsx

# Actualizar solo un avión
python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2020" PLANES-MSFS-2020.xlsx --only Cessna-C172

# Comprobar una sola fila (p. ej. la 44) del 747-FBW
python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2020" PLANES-MSFS-2020.xlsx --only 747-FBW --row 44

# Actualizar varias hojas concretas
python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2024" PLANES-MSFS-2024.xlsx --only TBM-930 --only A320-FBW
```

La carpeta de datos de cada Excel se deduce del año de su nombre:
`PLANES-MSFS-2020.xlsx` → `PLANES_MSFS_2020`.

### Lanzadores

`scripts/update_excell_all_files.bat` (Windows) y
`scripts/update_excell_all_files.sh` (Linux/macOS) abren el **modo asistido**:
preguntan qué Excel (o todos), qué hoja (o todas) y qué fila (o todas)
actualizar, y al final piden confirmación (con opción de simulacro).

**Windows**

```bat
scripts\update_excell_all_files.bat
```

> En PowerShell hay que anteponer `.\` → `.\scripts\update_excell_all_files.bat`.

**Linux / macOS**

```bash
./scripts/update_excell_all_files.sh
```

> Si el fichero ha perdido el permiso de ejecución: `chmod +x scripts/*.sh`.

El script escribe directamente sobre el `.xlsx`, sin generar copias `.bak`: el
histórico de Git es la red de seguridad. Si quieres ver antes qué cambiaría,
usa el modo asistido y elige simulacro (`N`) en el último paso.

### Actualizar el proyecto sin Git

Si no tienes Git, puedes actualizar los archivos del proyecto directamente
desde GitHub con el lanzador de tu sistema.

**Windows**

1. Abre la carpeta del proyecto en el Explorador de Windows.
2. Haz doble clic en `scripts/git_download.bat` (lanza
   `scripts/_git_download.ps1`, el motor PowerShell; el guion bajo indica que no
   se ejecuta directamente).
3. Confirma la actualización escribiendo `S` cuando lo pregunte.

**Linux / macOS**

```bash
./scripts/git_download.sh
```

Confirma la actualización escribiendo `S` cuando lo pregunte. El `.sh` necesita
`curl` o `wget`, y `unzip` o `python3`.

El actualizador descarga la última versión de la rama `main`. Reemplaza los
archivos del proyecto que ya existan, pero no borra archivos adicionales de la
carpeta. Antes de reemplazar un archivo, guarda la versión anterior en
`%LOCALAPPDATA%\MobiFlightConfig\backups` (Windows) o en
`~/.local/share/MobiFlightConfig/backups` (Linux/macOS; se puede cambiar con
`XDG_DATA_HOME`). Necesita conexión a Internet.

---

## 🚀 Cómo usarlo

1. Instala **MobiFlight** y **Arduino IDE**.
2. Carga el firmware de MobiFlight en tu placa Arduino Mega.
3. Abre el `.mfmc` correspondiente a tu panel para conectar los pines.
4. Abre el `.mfproj` del avión y versión de MSFS que quieras volar; MobiFlight
   aplicará los controles al simulador.
5. Consulta el Excel (o ejecuta el script tras editar los `.mfproj`) para
   mantener la documentación al día.

> Los nombres de dispositivo y los pines son **específicos de este montaje**.
> Si tu hardware difiere, ajusta los `.mfmc` / `.mfproj` a tu cableado.

---

## ⚠️ Aviso

Este es un proyecto **personal y no oficial**. No está afiliado ni respaldado por
Microsoft, Asobo Studio, MobiFlight, ni por los desarrolladores de los aviones
(FlyByWire, Asobo, etc.). *Microsoft Flight Simulator* es una marca registrada de
Microsoft Corporation. Las configuraciones se comparten con fines educativos y de
aficionado.

---

## 📄 Licencia

Todavía no hay una licencia definida. Antes de publicar el repositorio se
recomienda añadir un fichero `LICENSE`. Si quieres que otros puedan reutilizar
libremente estas configuraciones, una opción sencilla es **MIT**:

1. Crea un fichero `LICENSE` en la raíz.
2. Pega el texto de la licencia MIT con tu nombre y el año.

---

## 🤝 Contribuciones

¿Ideas, mejoras o soporte para más aviones? Abre un *issue* o envía un *pull
request*. Toda ayuda con nuevo hardware (potenciómetros, displays adicionales…)
es bienvenida.

---

## 🏭 Fabricación de las placas

En la carpeta [`Hardware/`](Hardware) están los **renders de las PCB** (ánverso
y reverso) de los dos paneles.

### Panel Autopilot + Radio

**Ánverso**

![PCB del panel Autopilot + Radio, ánverso](Hardware/Pcb-Autopilot-Front.png)

**Reverso**

![PCB del panel Autopilot + Radio, reverso](Hardware/Pcb-Autopilot-Rear.png)

### Panel Radio

**Ánverso**

![PCB del panel Radio, ánverso](Hardware/Pcb-Radio-Front.png)

**Reverso**

![PCB del panel Radio, reverso](Hardware/Pcb-Radio-Rear.png)

Son solo imágenes de referencia. Los **ficheros Gerber** para fabricar las
placas no se incluyen en el repositorio: si te interesan, **solicítamelos** y te los paso para que los envíes a tu fabricante de PCB.
