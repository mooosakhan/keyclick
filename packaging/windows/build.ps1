# Build KeyClick for Windows: packaging\dist\KeyClick\KeyClick.exe, then the
# installer dist\KeyClick-Setup-<version>.exe (needs Inno Setup 6).
# Run from any folder:  powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
$ErrorActionPreference = "Stop"
$Version = if ($env:KEYCLICK_VERSION) { $env:KEYCLICK_VERSION } else { "1.0.3" }
$env:KEYCLICK_VERSION = $Version
$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
Set-Location $Root

Write-Host "1/4  Python environment"
py -3 -m venv .build-venv-win
$Py = "$Root\.build-venv-win\Scripts\python.exe"
& $Py -m pip install -q --upgrade pip
& $Py -m pip install -q -r app\requirements.txt -r packaging\requirements-build.txt

Write-Host "2/4  Icons"
& $Py packaging\make_icons.py

Write-Host "3/4  App (PyInstaller)"
& $Py -m PyInstaller --noconfirm --clean --distpath packaging\dist --workpath packaging\build\pyi packaging\keyclick.spec

Write-Host "4/4  Installer (Inno Setup)"
$Iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") |
  Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) {
  Write-Host "Inno Setup 6 not found. Install it from https://jrsoftware.org/isdl.php and run this again,"
  Write-Host "or share packaging\dist\KeyClick\ as a zip (run KeyClick.exe inside it)."
  exit 0
}
& $Iscc /Q "/DVersion=$Version" packaging\windows\keyclick.iss
New-Item -ItemType Directory -Force dist | Out-Null
Copy-Item "packaging\dist\KeyClick-Setup-$Version.exe" dist\ -Force
Write-Host "Done: dist\KeyClick-Setup-$Version.exe"
