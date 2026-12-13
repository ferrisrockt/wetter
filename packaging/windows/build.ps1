<#
.SYNOPSIS
  Builds the Windows packages of wetter into dist\.

.DESCRIPTION
  1. wetter-<version>.pyz           single file, needs an installed Python 3.11+
  2. wetter-<version>-portable.exe  standalone program, no Python needed (PyInstaller)
  3. wetter-<version>-setup.exe     installer that adds wetter to PATH (only if Inno Setup 6 is installed)

.PARAMETER Python
  Python command to build with.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
#>
param([string]$Python = "py")
$ErrorActionPreference = "Stop"

# Native commands do not stop the script on their own.
function Invoke-Checked([string]$Command, [string[]]$Arguments) {
    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Command failed with exit code $LASTEXITCODE." }
}

$root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
Set-Location $root
$version = (Select-String -Path "src\wetter\__init__.py" -Pattern '^__version__ = "(.*)"').Matches[0].Groups[1].Value
$build = Join-Path $root "build"
if (Test-Path $build) { Remove-Item -Recurse -Force $build }
New-Item -ItemType Directory -Force -Path dist, "$build\app" | Out-Null

# --- 1. Single file ----------------------------------------------------------
Copy-Item -Recurse "src\wetter" "$build\app"
Get-ChildItem -Path "$build\app" -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Set-Content -Path "$build\app\__main__.py" -Encoding ASCII -Value @"
import sys
from wetter.cli import main
sys.exit(main())
"@
Invoke-Checked $Python @("-m", "zipapp", "$build\app", "-o", "dist\wetter-$version.pyz", "-p", "/usr/bin/env python3", "-c")

# --- 2. Standalone program ---------------------------------------------------
Invoke-Checked $Python @("-m", "pip", "install", "--quiet", "--upgrade", "pyinstaller", "tzdata")
# PyInstaller has to be able to import wetter to collect its data files.
$env:PYTHONPATH = "$root\src"
Invoke-Checked $Python @("-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--console", "--name", "wetter",
    "--distpath", "$build\exe", "--workpath", "$build\work", "--specpath", $build, "--paths", "$root\src",
    "--collect-data", "wetter", "--collect-data", "tzdata", "$build\app\__main__.py")
Copy-Item "$build\exe\wetter.exe" "dist\wetter-$version-portable.exe"

# --- 3. Installer (optional) -------------------------------------------------
$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) {
    Invoke-Checked $iscc @("/Q", "/DAppVersion=$version", "packaging\windows\wetter.iss")
} else {
    Write-Warning "Inno Setup 6 not found, skipping the installer (winget install JRSoftware.InnoSetup)."
}
Get-ChildItem dist
