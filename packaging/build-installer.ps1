# Builds the Companion folder, then the Windows installer (Inno Setup 6).
# Output: packaging\out-installer\GolpoVerse-Setup-<version>.exe
param(
    [string]$Version = "0.1.1",
    [string]$Tools = (Join-Path $PSScriptRoot "tools-venv")
)
$ErrorActionPreference = "Stop"
& (Join-Path $PSScriptRoot "build-companion.ps1") -Tools $Tools
& (Join-Path $PSScriptRoot "build-extension-zip.ps1") | Out-Null  # builds extension\dist
& "$Tools\Scripts\python.exe" -I (Join-Path $PSScriptRoot "make-notices.py")
if ($LASTEXITCODE -ne 0) { throw "Third-party notices could not be written" }

$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "C:\Program Files (x86)\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 is not installed. Install it with: winget install JRSoftware.InnoSetup" }

Push-Location $PSScriptRoot
& $iscc "/DAppVersion=$Version" "GolpoVerse.iss"
Pop-Location
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }
"Installer: " + (Join-Path $PSScriptRoot "out-installer\GolpoVerse-Setup-$Version.exe")
