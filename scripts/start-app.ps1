# Builds the web page if needed, starts the Companion and opens StoryVoice in your browser.
# Stop it with dev-stop.ps1. Use -NoBrowser to only start it.
param([switch]$NoBrowser)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$web = Join-Path $root "web-ui"
$built = Join-Path $web "dist\index.html"
$newest = Get-ChildItem (Join-Path $web "src"), (Join-Path $web "index.html"), (Join-Path $web "package-lock.json") -Recurse -File |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1

if (-not (Test-Path $built) -or $newest.LastWriteTime -gt (Get-Item $built).LastWriteTime) {
    "Building the web page..."
    Push-Location $web
    try {
        if (-not (Test-Path "node_modules")) { npm ci --no-audit --no-fund; if ($LASTEXITCODE -ne 0) { throw "npm ci failed. Node.js 22 or newer is required." } }
        npm run build
        if ($LASTEXITCODE -ne 0) { throw "Building the web page failed." }
    } finally { Pop-Location }
    # A running Companion only serves a page that existed when it started.
    & (Join-Path $PSScriptRoot "dev-stop.ps1")
}

& (Join-Path $PSScriptRoot "dev-start.ps1")

$dataDir = if ($env:STORYVOICE_DATA_DIR) { $env:STORYVOICE_DATA_DIR } else { Join-Path $env:LOCALAPPDATA "StoryVoice" }
$port = if ($env:STORYVOICE_PORT) { $env:STORYVOICE_PORT } else { "8765" }
if (-not $NoBrowser) {
    $token = (Get-Content (Join-Path $dataDir "auth_token") -Raw).Trim()
    Start-Process "http://127.0.0.1:$port/#token=$token"
    "Opened StoryVoice in your browser."
}
