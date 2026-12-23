# Builds the extension and zips it for Chrome Web Store upload or for loading by hand.
# Output: packaging\out\StoryVoice-extension-<version>.zip
$ErrorActionPreference = "Stop"
$ext = Join-Path (Split-Path $PSScriptRoot -Parent) "extension"
Push-Location $ext
npm ci --no-audit --no-fund
npm run build
Pop-Location
$version = (Get-Content (Join-Path $ext "manifest.json") -Raw | ConvertFrom-Json).version
$out = Join-Path $PSScriptRoot "out"
New-Item -ItemType Directory -Force $out | Out-Null
$zip = Join-Path $out "StoryVoice-extension-$version.zip"
Remove-Item $zip -ErrorAction SilentlyContinue
Compress-Archive -Path (Join-Path $ext "dist\*") -DestinationPath $zip
"Extension package: $zip"
