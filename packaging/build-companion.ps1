# Builds the Companion as a folder that runs without Python installed (PyInstaller, one folder).
# Output: packaging\out\StoryVoiceCompanion\ with the program and a web\ folder for the page.
# Needs Python 3.12 and internet access for the build tools only. The build itself is local.
param([string]$Tools = (Join-Path $PSScriptRoot "tools-venv"))
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$out = Join-Path $PSScriptRoot "out"

if (-not (Test-Path "$tools\Scripts\python.exe")) {
    py -3.12 -m venv $tools
    & "$tools\Scripts\python.exe" -m pip install -q -r (Join-Path $root "companion\requirements.txt") pyinstaller==6.22.3
    if ($LASTEXITCODE -ne 0) { throw "Could not install the build tools" }
}

Push-Location (Join-Path $root "web-ui")
npm ci --no-audit --no-fund
npm run build
if ($LASTEXITCODE -ne 0) { throw "The page did not build" }
Pop-Location

Push-Location (Join-Path $root "companion")
& "$tools\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --name StoryVoiceCompanion --icon (Join-Path $PSScriptRoot "GolpoVerse.ico") `
    --distpath $out --workpath (Join-Path $PSScriptRoot "build") --specpath (Join-Path $PSScriptRoot "build") `
    --exclude-module setuptools --exclude-module pkg_resources --exclude-module pip `
    --paths . --collect-all py3langid launch.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
Pop-Location

$program = Join-Path $out "StoryVoiceCompanion"
Copy-Item (Join-Path $root "web-ui\dist") (Join-Path $program "web") -Recurse -Force
"Built: $program"
