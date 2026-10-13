# ============================================================
#  _git_download.ps1
#  Motor de la actualizacion desde GitHub. No se ejecuta directo:
#  lo lanza git_download.bat (Windows).
# ============================================================

$ErrorActionPreference = "Stop"

$repoUrl = "https://github.com/apachebcn/Mobiflight-AutoPilot-Radio-Boards-Project/archive/refs/heads/main.zip"
$destination = (Get-Item $PSScriptRoot).Parent.FullName
$tempDirectory = Join-Path ([System.IO.Path]::GetTempPath()) ("MobiFlight-update-" + [guid]::NewGuid().ToString("N"))
$backupRoot = Join-Path $env:LOCALAPPDATA "MobiFlightConfig\backups"

try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    New-Item -ItemType Directory -Path $tempDirectory | Out-Null

    $zipPath = Join-Path $tempDirectory "repository.zip"
    $extractPath = Join-Path $tempDirectory "extracted"

    Write-Host "Descargando la ultima version del proyecto..."
    Invoke-WebRequest -Uri $repoUrl -OutFile $zipPath -UseBasicParsing

    $stream = [System.IO.File]::OpenRead($zipPath)
    try {
        $signature = New-Object byte[] 4
        $bytesRead = $stream.Read($signature, 0, $signature.Length)
    }
    finally {
        $stream.Dispose()
    }
    if ($bytesRead -lt 4 -or
        $signature[0] -ne 0x50 -or $signature[1] -ne 0x4B -or
        $signature[2] -ne 0x03 -or $signature[3] -ne 0x04) {
        throw "GitHub no entrego un ZIP valido. Comprueba que el repositorio sea publico, que la rama main exista y que tengas acceso a Internet."
    }

    Write-Host "Preparando los archivos..."
    Expand-Archive -LiteralPath $zipPath -DestinationPath $extractPath
    Remove-Item -LiteralPath $zipPath -Force

    $sourceDirectories = @(Get-ChildItem -LiteralPath $extractPath -Directory -Force)
    $source = $null
    if ($sourceDirectories.Count -eq 1) {
        $source = $sourceDirectories[0]
    }
    $batAtRoot = Test-Path (Join-Path $source.FullName "git_download.bat")
    $batInScripts = Test-Path (Join-Path $source.FullName (Join-Path "scripts" "git_download.bat"))
    if ($null -eq $source -or
        -not (Test-Path (Join-Path $source.FullName "README.md")) -or
        -not ($batAtRoot -or $batInScripts)) {
        throw "El ZIP descargado no tiene la estructura esperada. No se modifico la carpeta."
    }

    $files = @(Get-ChildItem -LiteralPath $source.FullName -File -Recurse -Force)
    if ($files.Count -eq 0) {
        throw "La descarga no contiene archivos. No se modifico la carpeta."
    }

    Write-Host ""
    Write-Host "Carpeta que se va a actualizar: $destination"
    Write-Host "Se reemplazaran los archivos del proyecto; los archivos adicionales no se borraran."
    Write-Host "Los archivos existentes que se reemplacen se guardaran en una copia de seguridad."
    $answer = Read-Host "¿Quieres continuar? (S/N)"
    if ($answer -notmatch "^(s|si|sí)$") {
        Write-Host "Actualizacion cancelada. No se modifico ningun archivo."
        exit 0
    }

    $backupPath = Join-Path $backupRoot (Get-Date -Format "yyyyMMdd-HHmmss")
    $copiedCount = 0
    $backupCount = 0

    foreach ($file in $files) {
        $relativePath = $file.FullName.Substring($source.FullName.Length).TrimStart([char[]]"\/")
        $targetPath = Join-Path $destination $relativePath

        if (Test-Path -LiteralPath $targetPath -PathType Leaf) {
            $savedPath = Join-Path $backupPath $relativePath
            $savedDirectory = Split-Path -Parent $savedPath
            New-Item -ItemType Directory -Path $savedDirectory -Force | Out-Null
            Copy-Item -LiteralPath $targetPath -Destination $savedPath -Force
            $backupCount++
        }

        $targetDirectory = Split-Path -Parent $targetPath
        New-Item -ItemType Directory -Path $targetDirectory -Force | Out-Null
        Copy-Item -LiteralPath $file.FullName -Destination $targetPath -Force
        $copiedCount++
    }

    Write-Host ""
    Write-Host "Actualizacion completada correctamente."
    Write-Host "Archivos actualizados: $copiedCount"
    if ($backupCount -gt 0) {
        Write-Host "Copia de seguridad de los archivos reemplazados: $backupPath"
    }
    Write-Host "Ya puedes cerrar esta ventana."
}
catch {
    [Console]::Error.WriteLine("ERROR: " + $_.Exception.Message)
    exit 1
}
finally {
    if (Test-Path -LiteralPath $tempDirectory) {
        Remove-Item -LiteralPath $tempDirectory -Recurse -Force
    }
}
