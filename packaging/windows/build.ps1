<#
.SYNOPSIS
  Baut die Windows-Pakete von wetter.

.DESCRIPTION
  1. dist\wetter-<version>.pyz       Einzeldatei, braucht installiertes Python 3.11+
  2. dist\wetter.exe                 eigenstaendige EXE (PyInstaller, kein Python noetig)
  3. dist\wetter-<version>-setup.exe Installer mit PATH-Eintrag (nur wenn Inno Setup 6 installiert ist)

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
#>
$ErrorActionPreference = "Stop"
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
Set-Location $root

$version = (Select-String -Path "src\wetter\__init__.py" -Pattern '__version__ = "(.*)"').Matches[0].Groups[1].Value
New-Item -ItemType Directory -Force -Path dist | Out-Null

# --- 1. zipapp -------------------------------------------------------------
$tmp = Join-Path ([IO.Path]::GetTempPath()) ("wetter-build-" + [guid]::NewGuid())
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
Copy-Item -Recurse "src\wetter" $tmp
Get-ChildItem -Path $tmp -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Set-Content -Path (Join-Path $tmp "__main__.py") -Encoding ASCII -Value @"
import sys
from wetter.cli import main
sys.exit(main())
"@
py -3 -m zipapp $tmp -o "dist\wetter-$version.pyz" -p "/usr/bin/env python3" -c
Write-Host "dist\wetter-$version.pyz"

# --- 2. PyInstaller-EXE ----------------------------------------------------
py -3 -m pip install --quiet --upgrade pyinstaller tzdata
py -3 -m PyInstaller --noconfirm --clean --onefile --console --name wetter `
    --distpath dist --workpath build\pyinstaller --specpath build `
    --paths src --collect-data wetter --collect-data tzdata `
    (Join-Path $tmp "__main__.py")
Remove-Item -Recurse -Force $tmp
Write-Host "dist\wetter.exe"

# --- 3. Installer (optional) ----------------------------------------------
$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) {
    & $iscc "/DAppVersion=$version" "packaging\windows\wetter.iss"
    Write-Host "dist\wetter-$version-setup.exe"
} else {
    Write-Host "Inno Setup 6 nicht gefunden - Installer wird uebersprungen (winget install JRSoftware.InnoSetup)."
}
