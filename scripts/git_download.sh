#!/usr/bin/env bash
# ============================================================
#  git_download.sh
#  Actualiza los archivos del proyecto desde GitHub (rama main)
#  sin necesidad de tener Git instalado.
#
#  Equivalente Linux/macOS de git_download.bat (+ _git_download.ps1)
#
#  Uso:
#     scripts/git_download.sh
#
#  Descarga la ultima version de la rama main, reemplaza los archivos del
#  proyecto y guarda copia de los reemplazados en
#  $XDG_DATA_HOME/MobiFlightConfig/backups (por defecto
#  ~/.local/share/MobiFlightConfig/backups). Necesita curl o wget, y unzip
#  o python3.
# ============================================================
set -u

REPO_URL="https://github.com/apachebcn/Mobiflight-AutoPilot-Radio-Boards-Project/archive/refs/heads/main.zip"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DESTINATION="$(cd "$SCRIPT_DIR/.." && pwd)"
BACKUP_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}/MobiFlightConfig/backups"
TEMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/MobiFlight-update-XXXXXX")"

cleanup() {
    rm -rf "$TEMP_DIR"
}
trap cleanup EXIT

abort() {
    echo "ERROR: $1" >&2
    exit 1
}

# -- Herramientas necesarias -----------------------------------
DOWNLOADER=""
if command -v curl >/dev/null 2>&1; then
    DOWNLOADER="curl"
elif command -v wget >/dev/null 2>&1; then
    DOWNLOADER="wget"
else
    abort "Necesitas curl o wget para descargar la actualizacion."
fi

EXTRACTOR=""
if command -v unzip >/dev/null 2>&1; then
    EXTRACTOR="unzip"
elif command -v python3 >/dev/null 2>&1; then
    EXTRACTOR="python3"
else
    abort "Necesitas unzip o python3 para descomprimir la descarga."
fi

ZIP_PATH="$TEMP_DIR/repository.zip"
EXTRACT_PATH="$TEMP_DIR/extracted"

echo "============================================================"
echo "  Actualizar MobiFlight Configs"
echo "============================================================"
echo

echo "Descargando la ultima version del proyecto..."
if [ "$DOWNLOADER" = "curl" ]; then
    curl -fsSL "$REPO_URL" -o "$ZIP_PATH" ||
        abort "No se pudo descargar el repositorio. Comprueba que tengas acceso a Internet."
else
    wget -q "$REPO_URL" -O "$ZIP_PATH" ||
        abort "No se pudo descargar el repositorio. Comprueba que tengas acceso a Internet."
fi

SIGNATURE="$(head -c 4 "$ZIP_PATH" | od -An -tx1 | tr -d ' \n')"
if [ "$SIGNATURE" != "504b0304" ]; then
    abort "GitHub no entrego un ZIP valido. Comprueba que el repositorio sea publico, que la rama main exista y que tengas acceso a Internet."
fi

echo "Preparando los archivos..."
mkdir -p "$EXTRACT_PATH"
if [ "$EXTRACTOR" = "unzip" ]; then
    unzip -q -o "$ZIP_PATH" -d "$EXTRACT_PATH" ||
        abort "No se pudo descomprimir la descarga."
else
    python3 -m zipfile -e "$ZIP_PATH" "$EXTRACT_PATH" ||
        abort "No se pudo descomprimir la descarga."
fi
rm -f "$ZIP_PATH"

# -- Estructura esperada: un unico directorio con el proyecto --
SOURCE=""
TOP_COUNT=0
for directory in "$EXTRACT_PATH"/*/; do
    [ -d "$directory" ] || continue
    TOP_COUNT=$((TOP_COUNT + 1))
    SOURCE="${directory%/}"
done

if [ "$TOP_COUNT" -ne 1 ] ||
    [ ! -f "$SOURCE/README.md" ] ||
    { [ ! -f "$SOURCE/git_download.bat" ] &&
        [ ! -f "$SOURCE/scripts/git_download.bat" ] &&
        [ ! -f "$SOURCE/scripts/git_download.sh" ]; }; then
    abort "El ZIP descargado no tiene la estructura esperada. No se modifico la carpeta."
fi

echo
echo "Carpeta que se va a actualizar: $DESTINATION"
echo "Se reemplazaran los archivos del proyecto; los archivos adicionales no se borraran."
echo "Los archivos existentes que se reemplacen se guardaran en una copia de seguridad."
printf '¿Quieres continuar? (S/N) '
ANSWER=""
read -r ANSWER

shopt -s nocasematch
if [[ "$ANSWER" =~ ^(s|si|sí)$ ]]; then
    :
else
    echo "Actualizacion cancelada. No se modifico ningun archivo."
    exit 0
fi

BACKUP_PATH="$BACKUP_ROOT/$(date +%Y%m%d-%H%M%S)"
COPIED_COUNT=0
BACKUP_COUNT=0

while IFS= read -r -d '' file; do
    RELATIVE_PATH="${file#"$SOURCE"/}"
    TARGET_PATH="$DESTINATION/$RELATIVE_PATH"

    if [ -f "$TARGET_PATH" ]; then
        mkdir -p "$BACKUP_PATH/$(dirname "$RELATIVE_PATH")"
        cp -p "$TARGET_PATH" "$BACKUP_PATH/$RELATIVE_PATH"
        BACKUP_COUNT=$((BACKUP_COUNT + 1))
    fi

    mkdir -p "$(dirname "$TARGET_PATH")"
    cp -p "$file" "$TARGET_PATH"
    COPIED_COUNT=$((COPIED_COUNT + 1))
done < <(find "$SOURCE" -type f -print0)

# Los ZIP no siempre conservan el permiso de ejecucion de los scripts
chmod +x "$DESTINATION"/scripts/*.sh 2>/dev/null || true

echo
echo "Actualizacion completada correctamente."
echo "Archivos actualizados: $COPIED_COUNT"
if [ "$BACKUP_COUNT" -gt 0 ]; then
    echo "Copia de seguridad de los archivos reemplazados: $BACKUP_PATH"
fi
