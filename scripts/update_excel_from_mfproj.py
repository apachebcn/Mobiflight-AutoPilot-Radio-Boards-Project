#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
update_excel_from_mfproj.py
===========================

Coteja los ficheros MobiFlight (.mfproj) de una carpeta con un libro Excel
(PLANES-MSFS-*.xlsx) y actualiza, en la hoja de cada avión, las columnas:

    * ACTIVADO  (también reconocida como ESTADO / ACTIVO)
    * CODIGO    (también reconocida como MOBIFLIGHT COMMAND / MOBIFLIGHT CODE)

Uso (recomendado): modo asistido, sin argumentos. El script va preguntando:
    python scripts/update_excel_from_mfproj.py

    PASO 1  ¿Qué Excel actualizar?  (los .xlsx de la raíz, o todos)
    PASO 2  ¿Qué hoja?              (solo si se eligió un Excel concreto)
    PASO 3  ¿Qué fila?              (solo si se eligió una hoja concreta)
    PASO 4  Resumen y confirmación  (S = guardar, N = simulacro, Q = salir)

    Si se elige "todos los Excel", o "todas las hojas", se actualiza todo y se
    pasan por alto las preguntas de hoja y/o fila. En el paso 4, la opción de
    simulacro permite ver qué cambiaría sin guardar nada.

Uso automático (sin preguntas), indicando carpeta y Excel:
    python scripts/update_excel_from_mfproj.py <carpeta_mfproj> <fichero.xlsx> [opciones]

    En este modo no hay confirmación ni simulacro: el script siempre guarda.

Ejemplo:
    python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2020" PLANES-MSFS-2020.xlsx

Opciones:
    --only SHEET              Procesa SOLO la hoja indicada (por el nombre EXACTO
                              de la pestaña) en lugar de todas. Se puede repetir:
                                  --only Cessna-C172 --only H125
    --row N                   Procesa SOLO la fila N (número de fila de Excel).
                              Requiere una sola hoja.

Ejemplos:
    # Modo asistido (preguntas, con opción de simulacro antes de guardar)
    python scripts/update_excel_from_mfproj.py

    # Actualizar TODOS los aviones del libro de 2020
    python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2020" PLANES-MSFS-2020.xlsx

    # Actualizar solo la fila 44 del A320
    python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2020" PLANES-MSFS-2020.xlsx --only FBW-A320 --row 44

    # Varias hojas concretas
    python scripts/update_excel_from_mfproj.py "PLANES_MSFS_2020" PLANES-MSFS-2020.xlsx --only Cessna-C172 --only H125

Nota: los ficheros .mfproj que empiezan por "old-" se ignoran siempre.
      El nombre de --only debe coincidir EXACTAMENTE con el de la pestaña.
      La carpeta de datos de cada Excel se deduce del año de su nombre:
      PLANES-MSFS-2020.xlsx -> PLANES_MSFS_2020.

Estructura del Excel (hojas de avión):
    A=MEGA   B=grupo   C=MOBIFLIGHT CONFIG NAME   D=Referencia
    E=ACTIVADO   F=REVISION   G=MOBIFLIGHT COMMAND
    (en H125: E=ESTADO, F=MOBIFLIGHT CODE)

El script:
  1. Empareja cada .mfproj con su hoja del Excel por coincidencia de nombre.
  2. Localiza las columnas por cabecera (Referencia, ACTIVADO y CODIGO; y, si
     existe, MOBIFLIGHT CONFIG NAME).
  3. Empareja fila<->item por el 'Name' del item (columna MOBIFLIGHT CONFIG NAME).
     Si esa celda está vacía o el nombre no existe en el .mfproj, la fila
     queda como "not found".
  4. Borra el contenido previo de ACTIVADO y CODIGO en todas las filas de datos.
  5. Rellena ACTIVADO con:  SÍ / NO / SÍ, pero sin comando / NO, pero con comando
     (o "not found" si no encuentra el item en el .mfproj).
  6. Pinta en ROJO las filas anómalas.
"""

from __future__ import annotations

import argparse
import copy
import glob
import json
import os
import re
import sys
import time
import unicodedata
from difflib import SequenceMatcher

try:
    import openpyxl
    from openpyxl.styles import Font
except ImportError:  # pragma: no cover
    sys.exit("Falta openpyxl.  Instálalo con:  pip install openpyxl")

# --------------------------------------------------------------------------- #
# Valores de la columna ACTIVADO
# --------------------------------------------------------------------------- #
VAL_ACTIVE_OK = "SÍ"
VAL_INACTIVE = "NO"
VAL_ACTIVE_NO_CODE = "SÍ, pero sin comando"
VAL_INACTIVE_WITH_CODE = "NO, pero con comando"
VAL_NOT_FOUND = "not found"

RED = "FFFF0000"
BLACK = "FF000000"

# Palabras que forman la "pieza" final del nombre de un item y no son sección
PIECE_WORDS = {
    "display", "led", "encoder", "push", "pull", "button", "btn",
    "select", "reset", "bright", "brightness", "pwm", "vars", "var",
    "pantalla", "reverse", "up", "down", "modes",
}


# --------------------------------------------------------------------------- #
# Utilidades de texto
# --------------------------------------------------------------------------- #
def norm(s: str) -> str:
    """Normaliza: minúsculas, sin acentos, solo alfanumérico separado por espacios."""
    if s is None:
        return ""
    s = str(s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def tokens(s: str) -> list[str]:
    return [t for t in norm(s).split(" ") if t]


def tok_match(a: str, b: str) -> bool:
    if a == b:
        return True
    if len(a) >= 2 and len(b) >= 2:
        return a.startswith(b) or b.startswith(a)
    return False


def ratio(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


# --------------------------------------------------------------------------- #
# Lectura de .mfproj (conservando el primer valor no nulo en claves duplicadas)
# --------------------------------------------------------------------------- #
def _pairs_hook(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            # Preferir el primer valor "con contenido" frente a uno nulo/vacío.
            if (d[k] in (None, "", [], {})) and v not in (None, "", [], {}):
                d[k] = v
        else:
            d[k] = v
    return d


def load_mfproj(path: str) -> dict:
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f, object_pairs_hook=_pairs_hook)


def is_real_mfproj(path: str) -> bool:
    """True solo para ficheros .mfproj 'reales', nunca para copias de seguridad.

    Descarta:
      - nombres que no acaben exactamente en '.mfproj'  ('x.mfproj.bak',
        'x.mfproj.bak-order', 'x.mfproj.bak-integrate', 'x.mfproj.bak-h125'...)
      - cualquier nombre que contenga '.bak'
      - los ficheros 'old-*' (versiones antiguas de referencia)
    La comprobación se hace sobre el NOMBRE del fichero (basename), no sobre la
    ruta, para que una carpeta llamada p.ej. '...-BAK' pueda seguir usándose
    como origen de datos.
    """
    base = os.path.basename(path).lower()
    if not base.endswith(".mfproj"):
        return False
    if ".bak" in base or base.startswith("old-"):
        return False
    return True


def list_mfprojs(folder: str) -> list:
    """Lista los .mfproj reales de una carpeta (ver is_real_mfproj)."""
    return [f for f in sorted(glob.glob(os.path.join(folder, "*.mfproj")))
            if is_real_mfproj(f)]


def first_nonempty(*values):
    for v in values:
        if v not in (None, "", [], {}):
            return v
    return None


def action_code(blk: dict):
    """Texto del comando de una acción de entrada (.mfproj).

    - Acciones MSFS ('MSFS2020CustomInputAction', etc.) -> campo 'Command'.
    - Acciones de variable ('VariableInputAction', ...) -> la 'Expression' de la
      variable (el valor que se le asigna). Así se rellenan también los items
      que, en vez de un K-evento, escriben una variable local.
    """
    c = blk.get("Command")
    if c:
        return c
    var = blk.get("Variable")
    if isinstance(var, dict):
        return var.get("Expression")
    return None


class Item:
    """Un ConfigItem del .mfproj, con lo necesario para el cotejo."""

    def __init__(self, raw: dict):
        self.raw = raw
        self.name = raw.get("Name") or ""
        self.type = raw.get("Type") or ""
        self.active = bool(raw.get("Active"))
        dev = raw.get("Device") or {}
        self.device_name = dev.get("Name")
        self.device_type = dev.get("Type")
        self.pin = dev.get("Pin")
        self.connector = dev.get("DisplayLedConnector")
        self.digits = dev.get("DisplayLedDigits")
        ctrl = raw.get("Controller") or {}
        self.controller = ctrl.get("Name") or ""
        self.device_type_name = raw.get("DeviceType") or ""

        self.encoder_codes = {}
        self.button_codes = {}
        self.source_value = None
        self.has_encoder = isinstance(raw.get("encoder"), dict)
        self.has_button = isinstance(raw.get("button"), dict)
        self.caret_n = self._compute_caret_n(raw)

        if self.type == "InputConfigItem":
            enc = raw.get("encoder")
            if isinstance(enc, dict):
                for ev in ("onLeft", "onLeftFast", "onRight", "onRightFast"):
                    blk = enc.get(ev)
                    if isinstance(blk, dict):
                        self.encoder_codes[ev] = action_code(blk)
            btn = raw.get("button")
            if isinstance(btn, dict):
                for ev in ("onPress", "onRelease", "onLongRelease", "onHold"):
                    blk = btn.get(ev)
                    if isinstance(blk, dict):
                        self.button_codes[ev] = action_code(blk)
        elif self.type == "OutputConfigItem":
            src = raw.get("Source") or {}
            scv = src.get("SimConnectValue") or {}
            self.source_value = scv.get("Value")

    # ---- códigos según el rol -------------------------------------------- #
    def code_for(self, role: str):
        """Devuelve el comando relevante (o None). role: left/right/button/output."""
        if role == "left":
            return first_nonempty(self.encoder_codes.get("onLeft"))
        if role == "right":
            return first_nonempty(self.encoder_codes.get("onRight"))
        if role == "button":
            return first_nonempty(
                self.button_codes.get("onPress"),
                self.button_codes.get("onRelease"),
                self.button_codes.get("onLongRelease"),
                self.button_codes.get("onHold"),
            )
        if role == "output":
            return first_nonempty(self.source_value)
        return None

    @staticmethod
    def _compute_caret_n(raw: dict):
        """Número de 'caret' si el item es una variante enmascarada (masking)."""
        pre = raw.get("Preconditions")
        if isinstance(pre, list):
            for p in pre:
                if not isinstance(p, dict) or not p.get("Active"):
                    continue
                ref = str(p.get("Ref") or "").lower()
                if "caret" in ref:
                    try:
                        return int(float(p.get("Value")))
                    except (TypeError, ValueError):
                        pass
        m = re.search(r"caret\D*(\d+)", raw.get("Name") or "", re.I)
        return int(m.group(1)) if m else None

    def is_encoder(self) -> bool:
        return (self.has_encoder
                or "encoder" in norm(self.device_type_name)
                or "encoder" in norm(self.device_type))

    def is_button(self) -> bool:
        return (not self.is_encoder()) and (
            self.has_button or "button" in norm(self.device_type_name))

    def is_shiftregister(self) -> bool:
        return (self.device_type == "ShiftRegister") or (self.device_type_name == "ShiftRegister")

    def is_display(self) -> bool:
        return (self.device_type == "LedModule") or (self.device_type_name == "Display Module")

    def section_tokens(self) -> list[str]:
        """Tokens del nombre sin la 'pieza' final (Display/Led/Push/1:2/...)."""
        parts = [p.strip() for p in re.split(r"\s*-\s*|\s{2,}", self.name) if p.strip()]
        while parts:
            last = norm(parts[-1])
            if re.fullmatch(r"\d+ \d+", last) or re.fullmatch(r"\d+", last):
                parts.pop()
                continue
            if last.replace(" ", "") in (w.replace(" ", "") for w in PIECE_WORDS):
                parts.pop()
                continue
            break
        return tokens(" ".join(parts))


# --------------------------------------------------------------------------- #
# Localización de columnas
# --------------------------------------------------------------------------- #
def scan_columns(ws):
    """Localiza las columnas por su cabecera.

    Devuelve un dict con:
        header_row : fila de cabecera
        ref        : columna 'Referencia'
        act        : columna ACTIVADO/ESTADO
        code       : columna CODIGO/COMMAND/CODE
        cfg        : columna 'MOBIFLIGHT CONFIG NAME' (Name del item) o None

    El vínculo fila<->item se hace por la columna `cfg` ('MOBIFLIGHT CONFIG
    NAME'), que lleva el `Name` del item de MobiFlight.
    """
    header_row = 1
    col_act = col_code = col_ref = col_cfg = None
    for c in range(1, ws.max_column + 1):
        h = norm(ws.cell(row=header_row, column=c).value)
        if not h:
            continue
        if col_ref is None and "referencia" in h:
            col_ref = c
        if col_cfg is None and "config" in h and "name" in h:
            col_cfg = c
        if col_act is None and ("activ" in h or "estado" in h):
            col_act = c
        if col_code is None and ("codigo" in h or "code" in h or "command" in h or h == "mobiflight"):
            col_code = c
    if col_ref is None:
        col_ref = 3
    return {"header_row": header_row, "ref": col_ref, "act": col_act,
            "code": col_code, "cfg": col_cfg}


def find_columns(ws):
    """(compat) Devuelve (col_activado, col_codigo, col_referencia, fila_cabecera)."""
    d = scan_columns(ws)
    return d["act"], d["code"], d["ref"], d["header_row"]


# --------------------------------------------------------------------------- #
# Emparejamiento fichero .mfproj  ->  hoja
# --------------------------------------------------------------------------- #
def match_sheet(mfproj_name: str, sheet_names, skip=("Hardware", "Doc Funciones")):
    base = os.path.splitext(os.path.basename(mfproj_name))[0]
    base = re.sub(r"^old[-_ ]*", "", base, flags=re.I)
    base = re.sub(r"^planes[-_ ]*", "", base, flags=re.I)
    ftk = tokens(base)
    skipset = {skip} if isinstance(skip, str) else set(skip)

    best, best_score = None, -1.0
    for sh in sheet_names:
        if sh in skipset:
            continue
        stk = tokens(sh)
        score = 0.0
        for t in ftk:
            if any(tok_match(t, s) for s in stk):
                score += 2.0
                if t in stk:
                    score += 0.5
        score += ratio(norm(base), norm(sh))
        if score > best_score:
            best, best_score = sh, score
    return best, best_score


# --------------------------------------------------------------------------- #
# Hoja "Hardware": mapa (controlador, grupo, referencia) -> device
# (lo usa _fill_configname.py para generar la columna CONFIG NAME; el cotejo
#  principal de este script ya va directo por CONFIG NAME)
# --------------------------------------------------------------------------- #
def build_hardware_map(wb, hardware_sheet: str):
    """Mapa (controlador, grupo, referencia) -> {'device':..., 'type':..., 'config':...}.

    Localiza las columnas por cabecera: 'Referencia', 'Type',
    'MOBIFLIGHT HARDWARE NAME' (device) y 'MOBIFLIGHT CONFIG NAME' (config),
    con respaldo al layout antiguo (device = referencia + 2)."""
    if hardware_sheet not in wb.sheetnames:
        return {}
    ws = wb[hardware_sheet]
    hrow = 1
    col_ref = col_type = col_dev = col_cfg = None
    for c in range(1, ws.max_column + 1):
        h = norm(ws.cell(row=hrow, column=c).value)
        if not h:
            continue
        if col_ref is None and "referencia" in h:
            col_ref = c
        if col_type is None and h == "type":
            col_type = c
        if col_dev is None and "hardware" in h and "name" in h:
            col_dev = c
        if col_cfg is None and "config" in h and "name" in h:
            col_cfg = c
    if col_ref is None:
        col_ref = 3
    if col_type is None:
        col_type = col_ref + 1
    if col_dev is None:
        col_dev = col_ref + 2          # layout antiguo: 'Hardware Device Name'
    if col_cfg is None:
        col_cfg = col_dev + 1

    hw = {}
    last_a = last_b = ""
    for r in range(hrow + 1, ws.max_row + 1):
        a = ws.cell(row=r, column=1).value
        b = ws.cell(row=r, column=2).value
        ref = ws.cell(row=r, column=col_ref).value
        dev = ws.cell(row=r, column=col_dev).value
        typ = ws.cell(row=r, column=col_type).value
        cfg = ws.cell(row=r, column=col_cfg).value
        if a:
            last_a = str(a)
        if b:
            last_b = str(b)
        if not (ref and dev):
            continue
        key = (norm(last_a), norm(last_b), norm(ref))
        hw[key] = {"device": str(dev).strip(), "type": norm(typ),
                   "config": (str(cfg).strip() if cfg else None)}
    return hw


def split_device(dev: str):
    """'a-shift_595 [20]' -> ('a-shift_595', 20).  Sin índice -> (dev, None)."""
    if not dev:
        return None, None
    m = re.search(r"\[\s*(\d+)\s*\]", dev)
    idx = int(m.group(1)) if m else None
    base = re.sub(r"\[\s*\d+\s*\]", "", dev).strip()
    return base, idx


def role_from_device(dev: str):
    """Deduce el rol a partir del nombre del dispositivo de hardware."""
    d = norm(dev)
    if not d:
        return None
    if "shift" in d or "595" in d:
        return "led"
    if "max" in d or "7219" in d or "disp" in d or "1637" in d:
        return "display"
    if "_push" in d or " push" in d or "btn" in d or "button" in d or "bright" in d:
        return "button"
    if "enc" in d:
        return "encoder"
    return None


def lookup_hardware(hardware_map, a, b, ref):
    """Busca el device en la hoja Hardware; si no hay coincidencia exacta de
    referencia, prueba por prefijo dentro del mismo (controlador, grupo)."""
    key = (norm(a), norm(b), norm(ref))
    if key in hardware_map:
        return hardware_map[key]
    rt = tokens(ref)
    if not rt:
        return None
    na, nb = norm(a), norm(b)
    for (ka, kb, kr), val in hardware_map.items():
        if ka == na and kb == nb and kr:
            kt = kr.split(" ")
            if kt and tok_match(rt[0], kt[0]):
                return val
    return None


# --------------------------------------------------------------------------- #
# Rol de una fila según su "Referencia"
# --------------------------------------------------------------------------- #
def parse_caret_ref(ref: str):
    """Devuelve N si la referencia es '<...> (Caret N)', si no None."""
    m = re.search(r"\(\s*caret\s*(\d+)\s*\)", ref or "", re.I)
    return int(m.group(1)) if m else None


def detect_role(ref: str) -> str:
    n = norm(ref)
    if "encoder" in n:
        if "izquierd" in n:
            return "encoder_left"
        if "derech" in n:
            return "encoder_right"
        return "button"          # p.ej. "Encoder Button" (reset)
    if "push" in n or "button" in n:
        return "button"
    if "pantalla" in n or "display" in n:
        return "display"
    if "led" in n:
        return "led"
    return "unknown"


ROLE_FILTER = {
    "encoder_left": lambda it: it.type == "InputConfigItem" and it.is_encoder(),
    "encoder_right": lambda it: it.type == "InputConfigItem" and it.is_encoder(),
    "button": lambda it: it.type == "InputConfigItem" and not it.is_encoder(),
    "led": lambda it: it.type == "OutputConfigItem" and it.is_shiftregister(),
    "display": lambda it: it.type == "OutputConfigItem" and it.is_display(),
}


def select_items(role, items, hw_dev, group, ref):
    """Elige el/los item(s) del .mfproj que corresponden a la fila."""
    pred = ROLE_FILTER.get(role)
    cands = [it for it in items if pred and pred(it)]
    if not cands:
        return []

    base_dev, idx = split_device(hw_dev)

    # 1) Filtro por dispositivo de hardware (fuerte cuando existe)
    if base_dev:
        by_dev = [it for it in cands if norm(it.device_name) == norm(base_dev)]
        if by_dev:
            cands = by_dev

    # 2) Filtro por variante "caret" (masking): la fila original NO incluye las
    #    variantes enmascaradas; las filas "(Caret N)" toman solo su variante.
    want_caret = parse_caret_ref(ref)
    if want_caret is None:
        cands = [it for it in cands if it.caret_n is None]
    else:
        cands = [it for it in cands if it.caret_n == want_caret]
    if not cands:
        return []

    # Un encoder (p.ej. ADF/SQWAK) puede repartirse en varios items del mismo
    # dispositivo (un item por dígito): en ese caso se unen todos los comandos.
    if role in ("encoder_left", "encoder_right") and base_dev and len(cands) > 1:
        return cands

    # 3) Filtro por índice de pin / conector
    if idx is not None:
        if role == "led":
            by_idx = [it for it in cands if norm(it.pin) == norm(f"Output {idx}")]
        elif role == "display":
            by_idx = [it for it in cands if it.connector == idx]
        else:
            by_idx = []
        if by_idx:
            cands = by_idx

    # 3) Agrupación por sección + similitud de nombre
    gtoks = tokens(group)
    full = norm(f"{group} {ref}")

    def score(it):
        st = it.section_tokens()
        gscore = 0
        for t in gtoks:
            if any(tok_match(t, s) for s in st):
                gscore += 2
        return (gscore, ratio(full, norm(it.name)))

    scored = sorted(((score(it), it) for it in cands), key=lambda x: x[0], reverse=True)

    if role in ("encoder_left", "encoder_right", "button", "led"):
        # Un único item: el mejor puntuado.
        return [scored[0][1]]

    if role == "display":
        # Múltiples items display pueden compartir pantalla (8 dígitos -> 2 items,
        # ADF -> activo + standby, etc.). Nos quedamos con los de mejor sección;
        # si esa sección no acota, devolvemos todos los que empaten arriba.
        best_g = scored[0][0][0]
        top = [it for (sc, it) in scored if sc[0] == best_g]
        # Preferir mismo conector que el mejor si todos comparten sección
        best_conn = scored[0][1].connector
        same = [it for it in top if it.connector == best_conn]
        return same if same else top

    return [scored[0][1]]


# --------------------------------------------------------------------------- #
# Cálculo de ACTIVADO y CODIGO para una fila
# --------------------------------------------------------------------------- #
def compute_row(role, chosen: list[Item]):
    if not chosen:
        return VAL_NOT_FOUND, "", True

    code_field = {"encoder_left": "left", "encoder_right": "right",
                  "button": "button", "led": "output", "display": "output"}.get(role, "output")

    codes, has_code = [], []
    all_active = True
    for it in chosen:
        c = it.code_for(code_field)
        has_code.append(bool(c))
        if c:
            c = c.replace("\r\n", "\n").strip()
            if c and c not in codes:
                codes.append(c)
        all_active = all_active and it.active

    code_str = " | ".join(codes)
    all_have = all(has_code) and bool(codes)

    if all_active and all_have:
        val, red = VAL_ACTIVE_OK, False
    elif all_active and not all_have:
        val, red = VAL_ACTIVE_NO_CODE, True
    elif not all_active and all_have:
        val, red = VAL_INACTIVE_WITH_CODE, True
    else:
        val, red = VAL_INACTIVE, True
    return val, code_str, red


def apply_font(cell, red: bool):
    f = copy.copy(cell.font)
    f.color = Font(color=RED if red else BLACK).color
    cell.font = f


def format_table(columns, rows, indent="   ", gap="   ", align=None):
    """Devuelve las líneas de una tabla de texto con las columnas alineadas.

    `columns` son las cabeceras y `rows` la lista de filas (cada una con tantas
    celdas como cabeceras). `align` permite "l" o "r" por columna.
    """
    align = align or ["l"] * len(columns)
    widths = [max([len(str(h))] + [len(str(r[i])) for r in rows])
              for i, h in enumerate(columns)]

    def cell(value, i):
        s = str(value)
        return s.rjust(widths[i]) if align[i] == "r" else s.ljust(widths[i])

    def line(values):
        return (indent + gap.join(cell(v, i) for i, v in enumerate(values))).rstrip()

    out = [line(columns), indent + gap.join("-" * w for w in widths)]
    out += [line(r) for r in rows]
    return out


# --------------------------------------------------------------------------- #
# Procesado de una hoja
# --------------------------------------------------------------------------- #
def process_sheet(ws, items, row=None):
    """Coteja una hoja.

    Si `row` no es None se procesa SOLO esa fila de Excel (el resto de filas se
    deja tal cual), lo que permite comprobar una fila concreta sin tocar nada más.
    """
    cols = scan_columns(ws)
    col_act, col_code, col_ref = cols["act"], cols["code"], cols["ref"]
    col_cfg = cols["cfg"]
    hrow = cols["header_row"]
    summary = {"sheet": ws.title, "rows": 0, "counts": {}, "link": 0,
               "notfound": [], "anomalies": [], "ok": False}
    if col_act is None or col_code is None:
        print(f"   ! No encuentro columnas ACTIVADO/CODIGO en '{ws.title}' "
              f"(act={col_act}, code={col_code}). Se omite.")
        return summary

    # Índice item Name -> [Item]  (vínculo directo desde 'MOBIFLIGHT CONFIG NAME')
    by_name = {}
    for it in items:
        by_name.setdefault(norm(it.name), []).append(it)

    # Filas de datos
    last_col = max(c for c in (col_ref, col_code, col_cfg) if c)
    last_row = 0
    for r in range(hrow + 1, ws.max_row + 1):
        if any(ws.cell(row=r, column=c).value not in (None, "")
               for c in range(1, last_col + 1)):
            last_row = r

    # ---- Modo "solo una fila" ------------------------------------------- #
    if row is not None:
        summary["row"] = row
        if row <= hrow:
            print(f"   ! La fila {row} es la cabecera de '{ws.title}'. Nada que hacer.")
            return summary
        if row > ws.max_row:
            print(f"   ! La fila {row} está fuera de '{ws.title}' "
                  f"(última fila con datos: {last_row or '-'}).")
            return summary
        if not ws.cell(row=row, column=col_ref).value:
            print(f"   ! La fila {row} de '{ws.title}' no tiene 'Referencia'. "
                  f"Nada que cotejar.")
            return summary
        first_row, final_row = row, row
    else:
        if last_row <= hrow:
            print(f"   ! '{ws.title}' sin filas de datos.")
            return summary
        first_row, final_row = hrow + 1, last_row

    # 1) Borrar el contenido previo de ACTIVADO y CODIGO en las filas a tratar
    for r in range(first_row, final_row + 1):
        for c in (col_act, col_code):
            ws.cell(row=r, column=c).value = None

    # 2) Recorrer filas rellenando
    last_a = last_b = ""
    if row is not None:
        # Heredar el grupo (columnas A/B) de las filas de arriba, que es lo que
        # usan las filas sin valor propio de esas columnas.
        for rr in range(hrow + 1, row):
            va = ws.cell(row=rr, column=1).value
            vb = ws.cell(row=rr, column=2).value
            if va:
                last_a = str(va)
            if vb:
                last_b = str(vb)
    counts = {}
    n_link = 0
    notfound, anomalies = [], []

    for r in range(first_row, final_row + 1):
        a = ws.cell(row=r, column=1).value
        b = ws.cell(row=r, column=2).value
        ref = ws.cell(row=r, column=col_ref).value
        if a:
            last_a = str(a)
        if b:
            last_b = str(b)
        if not ref or not str(ref).strip():
            continue

        role = detect_role(str(ref))
        cfg_name = ws.cell(row=r, column=col_cfg).value if col_cfg else None

        # Cotejo DIRECTO por el 'Name' del item (columna MOBIFLIGHT CONFIG NAME)
        chosen = None
        if cfg_name and str(cfg_name).strip():
            chosen = by_name.get(norm(cfg_name))
            if not chosen:                       # por si el nombre es 'A | B'
                chosen = []
                for part in str(cfg_name).split("|"):
                    chosen += by_name.get(norm(part), [])
            # Si hay VARIOS items con el mismo Nombre (clones para pruebas),
            # se ignoran los desactivados y se usan solo los activos.
            if chosen and len(chosen) > 1:
                active = [it for it in chosen if it.active]
                if active:
                    chosen = active
            if chosen:
                n_link += 1

        val, code, red = compute_row(role, chosen)

        cell_a = ws.cell(row=r, column=col_act)
        cell_c = ws.cell(row=r, column=col_code)
        cell_a.value = val
        cell_c.value = code
        apply_font(cell_a, red)
        apply_font(cell_c, red)

        counts[val] = counts.get(val, 0) + 1
        if val == VAL_NOT_FOUND:
            notfound.append((r, f"{last_a}/{last_b}/{ref}"))
        elif red:
            anomalies.append((r, str(ref), val))

    # ---- Informe en pantalla de esta hoja ------------------------------- #
    total = sum(counts.values())
    print(f"   Hoja '{ws.title}': {total} filas cotejadas  "
          f"({n_link} por CONFIG NAME, {total - n_link} sin vínculo)")
    for label in (VAL_ACTIVE_OK, VAL_INACTIVE, VAL_ACTIVE_NO_CODE,
                  VAL_INACTIVE_WITH_CODE, VAL_NOT_FOUND):
        if counts.get(label):
            mark = "" if label == VAL_ACTIVE_OK else "   <-- rojo"
            print(f"       {label:<24}: {counts[label]}{mark}")
    print(f"       {'Anomalías (rojo)':<24}: {len(anomalies)}")
    if notfound:
        print(f"       'not found' ({len(notfound)}):")
        for ln in format_table(["fila", "MEGA/grupo/Referencia"], notfound,
                               indent="         ", align=["r", "l"]):
            print(ln)
    if anomalies:
        print(f"       Detalle de anomalías ({len(anomalies)}):")
        for ln in format_table(["fila", "Referencia", "Estado"], anomalies,
                               indent="         ", align=["r", "l", "l"]):
            print(ln)

    summary.update({"rows": total, "counts": counts, "link": n_link,
                    "notfound": notfound, "anomalies": anomalies, "ok": True})
    return summary


# --------------------------------------------------------------------------- #
# Trabajos y modo asistido (preguntas interactivas)
# --------------------------------------------------------------------------- #
class _Cancelled(Exception):
    """El usuario ha decidido no continuar."""


class Job:
    """Un Excel a actualizar, con su carpeta de .mfproj y sus filtros."""

    def __init__(self, excel, folder, only=None, row=None):
        self.excel = excel
        self.folder = folder
        self.only = list(only) if only else None
        self.row = row


# Respuestas que se interpretan como "todas" / "salir" en los menús
_ALL = ("", "a", "all", "todos", "todas", "*")
_EXIT = ("q", "quit", "salir", "exit")


def _ask(prompt: str):
    """Lee una línea por teclado. Devuelve None si el usuario cancela."""
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        return None


def _menu(step, title, columns, rows, all_label):
    """Menú en forma de tabla numerada, con opción "todas".

    `columns` son las cabeceras de la tabla (la columna "nº" la añade el menú).
    `rows` es la lista de filas, cada una con tantas celdas como `columns`.
    Devuelve None (= todas) o el índice 0-based de la fila elegida.
    """
    print(f"\n{step} · {title}")
    numbered = [(i, *row) for i, row in enumerate(rows, 1)]
    for ln in format_table(["nº"] + list(columns), numbered,
                           align=["r"] + ["l"] * len(columns)):
        print(ln)
    print(f"\n   A) {all_label}")

    while True:
        raw = _ask(f"\n  Elige [1-{len(rows)} o A]  "
                   f"(Enter = {all_label.lower()}, q = salir): ")
        if raw is None:
            raise _Cancelled()
        raw = raw.strip().lower()
        if raw in _ALL:
            return None
        if raw in _EXIT:
            raise _Cancelled()
        if raw.isdigit() and 1 <= int(raw) <= len(rows):
            return int(raw) - 1
        print(f"  ! Opción no válida: «{raw}». Escribe un número entre 1 y "
              f"{len(rows)}, o A.")


def _ask_row(step, sheet_title, max_row):
    """Pregunta el número de fila de Excel. Devuelve None (= todas las filas)."""
    print(f"\n{step} · Hoja «{sheet_title}» · ¿Qué fila quieres actualizar?")
    print("  Escribe el número de fila de Excel (el que ves en la columna A), "
          "p. ej. 44.")
    while True:
        raw = _ask("  Fila  (Enter = todas las filas, q = salir): ")
        if raw is None:
            raise _Cancelled()
        raw = raw.strip().lower()
        if raw in _ALL:
            return None
        if raw in _EXIT:
            raise _Cancelled()
        if raw.isdigit() and int(raw) > 1:
            n = int(raw)
            if max_row and n > max_row:
                print(f"  (aviso) la hoja «{sheet_title}» solo llega a la fila "
                      f"{max_row}.")
            return n
        print("  ! Escribe un número de fila mayor que 1 "
              "(la fila 1 es la cabecera).")


def list_excels(root="."):
    """Lista los libros .xlsx de la raíz (ignora temporales y ocultos)."""
    out = []
    for path in sorted(glob.glob(os.path.join(root, "*.xlsx"))):
        base = os.path.basename(path)
        if base.startswith("~$") or base.startswith("."):
            continue
        out.append(os.path.normpath(path))
    return out


def folder_for_excel(excel, base_name="PLANES_MSFS"):
    """Deduce la carpeta de .mfproj a partir del año del nombre del Excel.

    PLANES-MSFS-2020.xlsx -> PLANES_MSFS_2020. Devuelve None si no la encuentra.
    """
    m = re.search(r"(\d{4})", os.path.basename(excel))
    if not m:
        return None
    year = m.group(1)

    direct = f"{base_name}_{year}"
    if os.path.isdir(direct):
        return direct

    # Respaldo: cualquier carpeta de la raíz cuyo nombre lleve el año.
    for name in sorted(os.listdir(".")):
        cand = os.path.join(".", name)
        if name.startswith(".") or not os.path.isdir(cand):
            continue
        if year in name and ("MSFS" in name.upper() or "PLANES" in name.upper()):
            return os.path.normpath(cand)
    return None


def _sheet_names(excel):
    """Nombres de las hojas de un libro, sin cargarlo entero."""
    wb = openpyxl.load_workbook(excel, read_only=True)
    try:
        return list(wb.sheetnames)
    finally:
        wb.close()


def _sheet_max_row(excel, sheet):
    """Última fila de una hoja, sin cargar el libro entero."""
    wb = openpyxl.load_workbook(excel, read_only=True)
    try:
        return wb[sheet].max_row
    finally:
        wb.close()


def _confirm(detail, jobs):
    """Muestra el resumen y pide confirmación. Devuelve (jobs, dry_run)."""
    print("\nPASO 4 · Resumen")
    print(f"  Selección : {detail}")
    print(f"  Excel(es) : {', '.join(os.path.basename(j.excel) for j in jobs)}")
    print("\n  ¿Empezar?")
    print("    S / Enter = actualizar y GUARDAR los Excel")
    print("    N         = SIMULACRO (mostrar sin guardar)")
    print("    Q         = cancelar")
    while True:
        raw = _ask("  Opción [S/N/Q]: ")
        if raw is None:
            raise _Cancelled()
        raw = raw.strip().lower()
        if raw in ("", "s", "si", "sí", "y", "yes"):
            return jobs, False
        if raw in ("n", "no"):
            return jobs, True
        if raw in _EXIT:
            raise _Cancelled()
        print("  ! Escribe S, N o Q.")


def run_wizard():
    """Pregunta paso a paso qué actualizar. Devuelve (jobs, dry_run)."""
    print("=" * 66)
    print(" ACTUALIZACION DE EXCELS MobiFlight   (ACTIVADO / CODIGO)")
    print(" Modo asistido: responde a las preguntas  (q = salir)")
    print("=" * 66)

    excels = list_excels()
    if not excels:
        sys.exit("No hay ficheros .xlsx en la raíz del proyecto.")

    # ---- PASO 1: qué Excel ----------------------------------------------- #
    rows = []
    for path in excels:
        folder = folder_for_excel(path)
        rows.append((os.path.basename(path),
                     folder if folder else "(no encontrada)",
                     str(len(list_mfprojs(folder))) if folder else "-"))

    idx = _menu("PASO 1", "¿Qué Excel quieres actualizar?",
                ["Excel (raíz del proyecto)", "Carpeta de .mfproj", "Nº .mfproj"],
                rows, "Todos los Excel")

    if idx is None:
        jobs = []
        for path in excels:
            folder = folder_for_excel(path)
            if not folder:
                print(f"  (aviso) Omito «{os.path.basename(path)}»: no encuentro "
                      f"su carpeta de .mfproj (se espera PLANES_MSFS_<año>).")
                continue
            jobs.append(Job(path, folder))
        if not jobs:
            sys.exit("No hay ningún Excel con carpeta de .mfproj asociada.")
        return _confirm("todos los Excel · todas las hojas · todas las filas", jobs)

    excel = excels[idx]
    folder = folder_for_excel(excel)
    if not folder:
        sys.exit(f"No encuentro la carpeta de .mfproj de "
                 f"«{os.path.basename(excel)}».\n"
                 f"        Se espera una carpeta PLANES_MSFS_<año>.")

    # ---- PASO 2: qué hoja (solo las que tienen .mfproj asociado) ---------- #
    names = _sheet_names(excel)
    linked = {}
    for path in list_mfprojs(folder):
        sh, _score = match_sheet(path, names)
        if sh:
            linked.setdefault(sh, []).append(os.path.basename(path))

    if not linked:
        sys.exit(f"Ninguna hoja de «{os.path.basename(excel)}» casa con los "
                 f"ficheros .mfproj de «{folder}».\n"
                 f"        Revisa la carpeta o el nombre de las pestañas.")

    rows = [(sh, ", ".join(linked[sh])) for sh in names if sh in linked]

    idx2 = _menu("PASO 2", f"Excel «{os.path.basename(excel)}» · "
                 f"¿Qué hoja quieres actualizar?",
                 ["Hoja (pestaña Excel)",
                  f"Fichero .mfproj detectado en {folder}"],
                 rows, "Todas las hojas")

    if idx2 is None:
        # Todas las hojas: se actualizan enteras, sin preguntar por la fila.
        return _confirm(f"{os.path.basename(excel)} · todas las hojas · "
                        f"todas las filas", [Job(excel, folder)])

    # ---- PASO 3: qué fila (solo con una hoja concreta) ------------------- #
    sheet = rows[idx2][0]

    row = _ask_row("PASO 3", sheet, _sheet_max_row(excel, sheet))
    detail = (f"{os.path.basename(excel)} · hoja «{sheet}» · "
              + (f"SOLO la fila {row}" if row else "todas las filas"))
    return _confirm(detail, [Job(excel, folder, only=[sheet], row=row)])


# --------------------------------------------------------------------------- #
# Ejecución
# --------------------------------------------------------------------------- #
def build_parser():
    ap = argparse.ArgumentParser(
        description="Actualiza ACTIVADO/CODIGO en el Excel desde .mfproj. "
                    "Sin argumentos: modo asistido (preguntas).")
    ap.add_argument("folder", nargs="?", help="Carpeta con los ficheros .mfproj")
    ap.add_argument("excel", nargs="?", help="Fichero Excel PLANES-MSFS-*.xlsx")
    ap.add_argument("--only", action="append", default=None, metavar="SHEET",
                    help="Procesar solo esta hoja (repetible)")
    ap.add_argument("--row", type=int, default=None, metavar="N",
                    help="Procesar solo la fila N de Excel")
    return ap


def print_summary(summaries, title="RESUMEN GLOBAL"):
    ok = [s for s in summaries if s["ok"]]
    tot_rows = sum(s["rows"] for s in ok)
    tot = {}
    for s in ok:
        for k, v in s["counts"].items():
            tot[k] = tot.get(k, 0) + v
    n_anom = sum(len(s["anomalies"]) for s in ok)

    print("=" * 66)
    print(f" {title}")
    print("=" * 66)
    print(f"   Hojas procesadas     : {len(ok)}")
    print(f"   Filas cotejadas      : {tot_rows}")
    for label in (VAL_ACTIVE_OK, VAL_INACTIVE, VAL_ACTIVE_NO_CODE,
                  VAL_INACTIVE_WITH_CODE, VAL_NOT_FOUND):
        if tot.get(label):
            print(f"     {label:<22}: {tot[label]}")
    print(f"     {'Anomalías (rojo)':<22}: {n_anom}")


def run_job(job, dry_run=False):
    """Procesa un Excel contra su carpeta de .mfproj. Devuelve los resúmenes."""
    print("=" * 66)
    print(" ACTUALIZACION DE EXCELS MobiFlight   (ACTIVADO / CODIGO)")
    print("=" * 66)
    print(f" Excel   : {job.excel}")
    print(f" Carpeta : {job.folder}")
    print(f" Modo    : {'SIMULACRO (no guarda)' if dry_run else 'ESCRITURA'}")
    if job.only:
        print(f" Hojas   : {', '.join(job.only)}")
    if job.row:
        print(f" Fila    : {job.row}")
    print()

    files = list_mfprojs(job.folder)
    if not files:
        print(f"   ! No hay ficheros .mfproj en «{job.folder}».\n")
        return []

    wb = openpyxl.load_workbook(job.excel)

    summaries = []
    for path in files:
        sheet, _score = match_sheet(path, wb.sheetnames)
        if not sheet:
            print(f"   ! {os.path.basename(path)}: sin hoja coincidente\n")
            continue
        if job.only and sheet not in job.only:
            continue          # fuera de la selección: ni se menciona
        print(f"-> {os.path.basename(path)}  =>  hoja '{sheet}'")

        doc = load_mfproj(path)
        items = [Item(raw) for cf in doc.get("ConfigFiles", [])
                 for raw in cf.get("ConfigItems", [])]
        print(f"   items en .mfproj: {len(items)}")

        summaries.append(process_sheet(wb[sheet], items, row=job.row))
        print()

    if dry_run:
        print(f"(SIMULACRO) No se ha modificado «{job.excel}».\n")
    else:
        wb.save(job.excel)
        print(f"Guardado          : {job.excel}\n")
    return summaries


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ap = build_parser()
    args = ap.parse_args(argv)

    if bool(args.folder) != bool(args.excel):
        ap.error("Indica la carpeta Y el Excel, o ninguno de los dos "
                 "(modo asistido).")

    t0 = time.time()

    if args.folder and args.excel:
        if not os.path.isdir(args.folder):
            sys.exit(f"Carpeta no encontrada: {args.folder}")
        if not os.path.isfile(args.excel):
            sys.exit(f"Excel no encontrado: {args.excel}")
        if args.row is not None and args.only and len(args.only) > 1:
            ap.error("--row solo tiene sentido con una única hoja.")
        jobs = [Job(args.excel, args.folder, only=args.only, row=args.row)]
        dry_run = False
    else:
        if args.only or args.row is not None:
            ap.error("--only y --row necesitan indicar también la carpeta "
                     "y el Excel.")
        if not sys.stdin.isatty():
            sys.exit("Modo asistido no disponible: la entrada no es interactiva."
                     "\n        Indica la carpeta y el Excel como argumentos.")
        try:
            jobs, wizard_dry = run_wizard()
        except _Cancelled:
            sys.exit("\nOperación cancelada. No se ha tocado ningún fichero.")
        dry_run = wizard_dry
        print(f"\n Modo real: "
              f"{'SIMULACRO (no guarda)' if dry_run else 'ESCRITURA'}\n")

    all_summaries = []
    for i, job in enumerate(jobs, 1):
        if len(jobs) > 1:
            print(f"#################  {i}/{len(jobs)}  "
                  f"{os.path.basename(job.excel)}  #################\n")
        all_summaries += run_job(job, dry_run=dry_run)

    print_summary(all_summaries)
    print(f"   Duración             : {time.time() - t0:.1f} s")

    if dry_run:
        print("\n(SIMULACRO) No se ha modificado ningún fichero.")


if __name__ == "__main__":
    main()
