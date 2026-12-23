# Checks what StoryVoice needs and installs the parts the user agreed to: the Ollama language model
# and the voice. Safe to run again. Exit code 0 when everything is ready.
$ErrorActionPreference = "Continue"
$language = "qwen3.5:4b"

$ollama = (Get-Command ollama -ErrorAction SilentlyContinue).Source
if (-not $ollama) { $ollama = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe" }
if (-not (Test-Path $ollama)) {
    "Ollama is not installed. Install it from https://ollama.com/download, then run GolpoVerse setup again."
    exit 2
}
$env:Path = "$(Split-Path $ollama);$env:Path"

$running = $true
try { Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 2 | Out-Null } catch { $running = $false }
if (-not $running) {
    "Starting Ollama"
    Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        Start-Sleep -Milliseconds 500
        try { Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 1 | Out-Null; $running = $true; break } catch { }
    }
    if (-not $running) { "Ollama did not start. Open Ollama once from the Start menu, then run setup again."; exit 3 }
}

if (-not ((& $ollama list | Out-String) -match [regex]::Escape($language))) {
    "Downloading the language model $language (about 3 GB)"
    & $ollama pull $language
    if ($LASTEXITCODE -ne 0) { "The language model could not be downloaded. Check the connection and run setup again."; exit 4 }
}

& (Join-Path $PSScriptRoot "setup-speech.ps1")
if ($LASTEXITCODE -ne 0) { "The voice could not be set up. Run setup again."; exit 5 }
"GolpoVerse is ready."
exit 0
