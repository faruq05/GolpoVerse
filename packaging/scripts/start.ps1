# Starts the GolpoVerse Companion hidden, unless it is already answering. Used by the Start menu,
# the sign-in option and the installer. Exit code 0 when the Companion answers, 1 when it does not.
$ErrorActionPreference = "Stop"
$app = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $app "companion\StoryVoiceCompanion.exe"
$port = if ($env:STORYVOICE_PORT) { [int]$env:STORYVOICE_PORT } else { 8765 }
$data = Join-Path $env:LOCALAPPDATA "GolpoVerse"
$health = "http://127.0.0.1:$port/api/v1/health"
New-Item -ItemType Directory -Force $data | Out-Null

try { Invoke-RestMethod $health -TimeoutSec 2 | Out-Null; exit 0 } catch { }

$process = Start-Process -FilePath $exe -WindowStyle Hidden -PassThru
Set-Content -Path (Join-Path $data "companion.pid") -Value $process.Id -Encoding ascii
for ($attempt = 0; $attempt -lt 60; $attempt++) {
    Start-Sleep -Milliseconds 500
    try { Invoke-RestMethod $health -TimeoutSec 1 | Out-Null; exit 0 } catch { }
}
exit 1
