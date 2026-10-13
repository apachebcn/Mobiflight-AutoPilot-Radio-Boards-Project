#!/usr/bin/env bash
# ============================================================
#  update_excell_all_files.sh
#  Lanzador del actualizador de los Excel PLANES-MSFS-*.xlsx
#  a partir de los ficheros .mfproj de cada carpeta.
#
#  Equivalente Linux/macOS de update_excell_all_files.bat
#
#  Abre el MODO ASISTIDO: el script te pregunta, paso a paso, que Excel
#  (o todos), que hoja (o todas) y que fila (o todas) quieres actualizar.
#
#  Uso (desde la raiz del proyecto):
#     scripts/update_excell_all_files.sh               (preguntas + guarda)
#
#  En el ultimo paso puedes elegir simulacro: muestra lo que cambiaria
#  sin guardar nada.
# ============================================================
set -u

# -- Raiz del proyecto: un nivel por encima de scripts/ --
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.." || {
    echo "[ERROR] No se pudo acceder a la raiz del proyecto." >&2
    exit 1
}

export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8

# -- Localizar el interprete de Python -------------------------
if command -v python3 >/dev/null 2>&1; then
    PY=python3
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    echo "[ERROR] No se ha encontrado Python 3. Instalalo y vuelve a intentarlo." >&2
    exit 1
fi

echo " Python : $PY"
echo

RESULT=0
if ! "$PY" "scripts/update_excel_from_mfproj.py" "$@"; then
    echo "[ERROR] El proceso ha devuelto un error." >&2
    RESULT=1
fi
echo

echo "============================================================"
if [ "$RESULT" -eq 0 ]; then
    echo " Proceso finalizado."
else
    echo " Proceso finalizado CON ERRORES. Revisa los mensajes anteriores."
fi
echo "============================================================"

exit "$RESULT"
