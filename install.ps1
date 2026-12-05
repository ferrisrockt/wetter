<#
.SYNOPSIS
  Installiert wetter unter Windows fuer den aktuellen Benutzer.

.DESCRIPTION
  Kopiert das Programm nach %LOCALAPPDATA%\Programs\wetter, legt dort wetter.cmd an
  und traegt den Ordner in den Benutzer-PATH ein. Benoetigt Python 3.11+ (python.org oder
  "winget install Python.Python.3.12"). Optional wird tzdata per pip installiert.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File install.ps1
  powershell -ExecutionPolicy Bypass -File install.ps1 -Uninstall
#>
param(
    [switch]$Uninstall,
    [string]$Target = (Join-Path $env:LOCALAPPDATA "Programs\wetter")
)
$ErrorActionPreference = "Stop"
$src = Split-Path -Parent $MyInvocation.MyCommand.Path

function Set-UserPath([string]$dir, [bool]$add) {
    $current = [Environment]::GetEnvironmentVariable("Path", "User")
    $parts = @()
    if ($current) { $parts = $current.Split(";") | Where-Object { $_ -and ($_ -ne $dir) } }
    if ($add) { $parts += $dir }
    [Environment]::SetEnvironmentVariable("Path", ($parts -join ";"), "User")
}

if ($Uninstall) {
    if (Test-Path $Target) { Remove-Item -Recurse -Force $Target }
    Set-UserPath $Target $false
    Write-Host "wetter entfernt. Konfiguration in $env:APPDATA\wetter bleibt erhalten."
    exit 0
}

# Python finden (py-Launcher bevorzugt)
$python = $null
foreach ($candidate in @(@("py", "-3"), @("python"), @("python3"))) {
    $exe = $candidate[0]
    $cmdArgs = @()
    if ($candidate.Length -gt 1) { $cmdArgs = $candidate[1..($candidate.Length - 1)] }
    if (Get-Command $exe -ErrorAction SilentlyContinue) {
        & $exe @cmdArgs -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)" 2>$null
        if ($LASTEXITCODE -eq 0) {
            $python = (& $exe @cmdArgs -c "import sys; print(sys.executable)").Trim()
            break
        }
    }
}
if (-not $python) {
    Write-Error "Python 3.11 oder neuer wird benoetigt (z. B. 'winget install Python.Python.3.12')."
}

New-Item -ItemType Directory -Force -Path (Join-Path $Target "lib\wetter\providers") | Out-Null
Copy-Item (Join-Path $src "src\wetter\*.py") (Join-Path $Target "lib\wetter") -Force
Copy-Item (Join-Path $src "src\wetter\config.example.toml") (Join-Path $Target "lib\wetter") -Force
Copy-Item (Join-Path $src "src\wetter\providers\*.py") (Join-Path $Target "lib\wetter\providers") -Force

$launcher = @"
@echo off
set "PYTHONPATH=%~dp0lib;%PYTHONPATH%"
"$python" -m wetter %*
"@
Set-Content -Path (Join-Path $Target "wetter.cmd") -Value $launcher -Encoding ASCII

# Zeitzonendaten (Windows hat keine IANA-Datenbank); Fehler sind nicht kritisch
try { & $python -m pip install --user --quiet tzdata 2>$null } catch { }

Set-UserPath $Target $true
Write-Host "wetter installiert: $Target\wetter.cmd"
Write-Host "Neues Terminal oeffnen, dann z. B.:  wetter Berlin   oder   wetter --init-config"
