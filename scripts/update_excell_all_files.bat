@echo off
REM ============================================================
REM  update_excell_all_files.bat
REM  Lanzador del actualizador de los Excel PLANES-MSFS-*.xlsx
REM  a partir de los ficheros .mfproj de cada carpeta.
REM
REM  Abre el MODO ASISTIDO: el script te pregunta, paso a paso, que Excel
REM  (o todos), que hoja (o todas) y que fila (o todas) quieres actualizar.
REM
REM  Uso (desde la raiz del proyecto):
REM     scripts\update_excell_all_files.bat               (preguntas + guarda)
REM
REM  En el ultimo paso puedes elegir simulacro: muestra lo que cambiaria
REM  sin guardar nada.
REM ============================================================
chcp 65001 >nul
setlocal
REM -- Raiz del proyecto: un nivel por encima de scripts\ --
cd /d "%~dp0.."

set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

REM -- Localizar el interprete de Python -------------------------
set "PY=python"
where %PY% >nul 2>nul || set "PY=c:\python314\python.exe"

%PY% "scripts\update_excel_from_mfproj.py" %*
if errorlevel 1 echo [ERROR] El proceso ha devuelto un error.
echo.

echo ============================================================
echo  Proceso finalizado.
echo ============================================================
pause
