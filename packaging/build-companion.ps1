# Builds the Companion as a folder that runs without Python installed (PyInstaller, one folder).
# Output: packaging\out\StoryVoiceCompanion\ with the program and a web\ folder for the page.
# Needs Python 3.12 and internet access for the build tools only. The build itself is local.
param([string]$Tools = (Join-Path $PSScriptRoot "tools-venv"))
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$out = Join-Path $PSScriptRoot "out"

if (-not (Test-Path "$tools\Scripts\python.exe")) {
    py -3.12 -m venv $tools
    & "$tools\Scripts\python.exe" -m pip install -q -r (Join-Path $root "companion\requirements.txt") pyinstaller
}

Push-Location (Join-Path $root "web-ui")
npm ci --no-audit --no-fund
npm run build
Pop-Location

Push-Location (Join-Path $root "companion")
& "$tools\Scripts\python.exe" -m PyInstaller --noconfirm --onedir --name StoryVoiceCompanion `
    --distpath $out --workpath (Join-Path $PSScriptRoot "build") --specpath (Join-Path $PSScriptRoot "build") `
    --paths . --collect-all py3langid launch.py
Pop-Location

$program = Join-Path $out "StoryVoiceCompanion"
Copy-Item (Join-Path $root "web-ui\dist") (Join-Path $program "web") -Recurse -Force
"Built: $program"
