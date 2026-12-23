# Installs what GolpoVerse needs: Ollama (if missing), the language model and the voice.
# Safe to run again. Exit code 0 when everything is ready.
param([switch]$PauseOnError)
$ErrorActionPreference = "Continue"
$ProgressPreference = "SilentlyContinue"
$language = "qwen3.5:4b"
$data = if ($env:STORYVOICE_DATA_DIR) { $env:STORYVOICE_DATA_DIR } else { Join-Path $env:LOCALAPPDATA "StoryVoice" }

function Stop-Setup($code, $message) {
    Write-Host $message
    if ($PauseOnError) { Read-Host "Press Enter to close" | Out-Null }
    exit $code
}

function Find-Ollama {
    $found = (Get-Command ollama -ErrorAction SilentlyContinue).Source
    if (-not $found) { $found = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe" }
    if (Test-Path $found) { $found }
}

$ollama = Find-Ollama
if (-not $ollama) {
    Write-Host "Downloading Ollama from ollama.com (about 1 GB)"
    $installer = Join-Path $env:TEMP "OllamaSetup.exe"
    & "$env:SystemRoot\System32\curl.exe" -L --fail -o $installer "https://ollama.com/download/OllamaSetup.exe"
    if ($LASTEXITCODE -ne 0) { Stop-Setup 2 "Ollama could not be downloaded. Check the connection, or install it from https://ollama.com/download, then run setup again." }
    # Only run it if Windows confirms it is signed by Ollama.
    $signature = Get-AuthenticodeSignature $installer
    if ($signature.Status -ne "Valid" -or $signature.SignerCertificate.Subject -notmatch "O=Ollama Inc\.") {
        Remove-Item $installer -Force
        Stop-Setup 2 "The downloaded Ollama installer is not signed by Ollama, so it was not run. Install Ollama from https://ollama.com/download, then run setup again."
    }
    Write-Host "Installing Ollama"
    Start-Process -FilePath $installer -ArgumentList "/SILENT", "/NORESTART" -Wait
    Remove-Item $installer -Force -ErrorAction SilentlyContinue
    $ollama = Find-Ollama
    if (-not $ollama) { Stop-Setup 2 "Ollama did not install. Install it from https://ollama.com/download, then run setup again." }
}
$env:Path = "$(Split-Path $ollama);$env:Path"

function Test-Ollama {
    try { Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 2 | Out-Null; $true } catch { $false }
}
if (-not (Test-Ollama)) {
    Write-Host "Starting Ollama"
    Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 60 -and -not (Test-Ollama); $attempt++) { Start-Sleep -Milliseconds 500 }
    if (-not (Test-Ollama)) { Stop-Setup 3 "Ollama did not start. Open Ollama once from the Start menu, then run setup again." }
}

if (-not ((& $ollama list | Out-String) -match [regex]::Escape($language))) {
    Write-Host "Downloading the language model $language (about 3 GB)"
    & $ollama pull $language
    if ($LASTEXITCODE -ne 0) { Stop-Setup 4 "The language model could not be downloaded. Update Ollama if it is old, check the connection, and run setup again." }
    # Remember that GolpoVerse downloaded it, so uninstall may remove it and never removes anyone else's.
    New-Item -ItemType Directory -Force $data | Out-Null
    Set-Content (Join-Path $data "pulled-language-model") $language -Encoding ascii
}

try { & (Join-Path $PSScriptRoot "setup-speech.ps1") }
catch { Stop-Setup 5 "The voice could not be set up: $($_.Exception.Message) Run setup again." }
Write-Host "GolpoVerse is ready."
exit 0
