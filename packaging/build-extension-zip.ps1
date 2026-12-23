# Builds the extension and zips it for Chrome Web Store upload or for loading by hand.
# Output: packaging\out\GolpoVerse-extension-<version>.zip
$ErrorActionPreference = "Stop"
$ext = Join-Path (Split-Path $PSScriptRoot -Parent) "extension"
Push-Location $ext
npm ci --no-audit --no-fund
npm run build
if ($LASTEXITCODE -ne 0) { throw "The extension did not build" }
Pop-Location
$version = (Get-Content (Join-Path $ext "manifest.json") -Raw | ConvertFrom-Json).version
$out = Join-Path $PSScriptRoot "out"
New-Item -ItemType Directory -Force $out | Out-Null
$zip = Join-Path $out "GolpoVerse-extension-$version.zip"
Remove-Item $zip -ErrorAction SilentlyContinue
Compress-Archive -Path (Join-Path $ext "dist\*") -DestinationPath $zip
"Extension package: $zip"
