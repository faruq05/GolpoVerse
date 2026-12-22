# Creates the virtual environment if needed and starts the Companion on 127.0.0.1 in the background.
$ErrorActionPreference = "Stop"
$companion = Join-Path (Split-Path $PSScriptRoot -Parent) "companion"
$python = Join-Path $companion ".venv\Scripts\python.exe"
$dataDir = if ($env:STORYVOICE_DATA_DIR) { $env:STORYVOICE_DATA_DIR } else { Join-Path $env:LOCALAPPDATA "StoryVoice" }
$port = if ($env:STORYVOICE_PORT) { $env:STORYVOICE_PORT } else { "8765" }
$health = "http://127.0.0.1:$port/api/v1/health"
$pidFile = Join-Path $dataDir "companion.pid"

try {
    Invoke-RestMethod $health -TimeoutSec 2 | Out-Null
    "Companion is already running on port $port."
    exit 0
} catch { }

if (-not (Test-Path $python)) {
    "Creating virtual environment..."
    py -3.12 -m venv (Join-Path $companion ".venv")
    if ($LASTEXITCODE -ne 0) { throw "Python 3.12 is required (py -3.12 failed)." }
    & $python -m pip install --quiet -r (Join-Path $companion "requirements-dev.txt")
    if ($LASTEXITCODE -ne 0) { throw "Installing dependencies failed." }
}

New-Item -ItemType Directory -Force $dataDir | Out-Null
# Use the repository's git-ignored model folder when it is there.
$repoModels = Join-Path (Split-Path $PSScriptRoot -Parent) ".models"
if (-not $env:STORYVOICE_MODEL_DIR -and (Test-Path (Join-Path $repoModels "snac"))) { $env:STORYVOICE_MODEL_DIR = $repoModels }
$process = Start-Process $python -ArgumentList "-m", "app.main" -WorkingDirectory $companion -WindowStyle Hidden -PassThru
Set-Content -Path $pidFile -Value $process.Id -Encoding ascii

foreach ($attempt in 1..60) {
    Start-Sleep -Milliseconds 500
    if ($process.HasExited) { break }
    try {
        Invoke-RestMethod $health -TimeoutSec 2 | Out-Null
        "Companion running at http://127.0.0.1:$port (PID $($process.Id))."
        "API token: $(Join-Path $dataDir 'auth_token')"
        "Log      : $(Join-Path $dataDir 'logs\companion.log')"
        exit 0
    } catch { }
}
throw "Companion did not become healthy. See $(Join-Path $dataDir 'logs\companion.log'), or run: cd companion; .venv\Scripts\python -m app.main"
