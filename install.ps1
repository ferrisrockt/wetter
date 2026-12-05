<#
.SYNOPSIS
  Installs wetter on Windows for the current user.

.DESCRIPTION
  Copies the program to %LOCALAPPDATA%\Programs\wetter, creates wetter.cmd there
  and adds the folder to the user PATH. Requires Python 3.11+ (python.org or
  "winget install Python.Python.3.12"). tzdata is installed via pip if possible.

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
    Write-Host "wetter removed. Configuration in $env:APPDATA\wetter is kept."
    exit 0
}

# Find Python (prefer the py launcher)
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
    Write-Error "Python 3.11 or newer is required (e.g. 'winget install Python.Python.3.12')."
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

# Timezone data (Windows has no IANA database); failures are not critical
try { & $python -m pip install --user --quiet tzdata 2>$null } catch { }

Set-UserPath $Target $true
Write-Host "wetter installed: $Target\wetter.cmd"
Write-Host "Open a new terminal, then e.g.:  wetter Berlin   or   wetter --init-config"
