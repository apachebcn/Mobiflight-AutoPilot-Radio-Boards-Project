@echo off
setlocal
chcp 65001 >nul
title Actualizar MobiFlight Configs

echo ============================================================
echo   Actualizar MobiFlight Configs
echo ============================================================
echo.

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0_git_download.ps1"
set "RESULTADO=%ERRORLEVEL%"

echo.
if not "%RESULTADO%"=="0" (
    echo No se pudo completar la actualizacion. Revisa el mensaje anterior.
)
pause
exit /b %RESULTADO%
