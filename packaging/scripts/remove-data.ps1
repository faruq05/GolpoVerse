# Run by the uninstaller only when the user chose to delete models and data.
# Removes the voice from Ollama, the language model only if GolpoVerse downloaded it, and the data folder.
# Ollama itself stays.
$ErrorActionPreference = "Continue"
$data = if ($env:STORYVOICE_DATA_DIR) { $env:STORYVOICE_DATA_DIR } else { Join-Path $env:LOCALAPPDATA "StoryVoice" }
$speech = if ($env:STORYVOICE_SPEECH_MODEL) { $env:STORYVOICE_SPEECH_MODEL } else { "storyvoice-svara" }

& (Join-Path $PSScriptRoot "stop.ps1")

$ollama = (Get-Command ollama -ErrorAction SilentlyContinue).Source
if (-not $ollama) { $ollama = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe" }
if (Test-Path $ollama) {
    try { Invoke-RestMethod "http://127.0.0.1:11434/api/version" -TimeoutSec 2 | Out-Null }
    catch { Start-Process -FilePath $ollama -ArgumentList "serve" -WindowStyle Hidden; Start-Sleep -Seconds 5 }
    & $ollama rm $speech
    $marker = Join-Path $data "pulled-language-model"
    if (Test-Path $marker) { & $ollama rm (Get-Content $marker -Raw).Trim() }
}

# A junction or link is removed as a link; what it points to is never touched.
function Remove-Tree($path) {
    $item = Get-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
    if (-not $item) { return }
    if ($item.PSIsContainer) {
        if (-not ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            Get-ChildItem -LiteralPath $path -Force | ForEach-Object { Remove-Tree $_.FullName }
        }
        [IO.Directory]::Delete($path)
    } else {
        Remove-Item -LiteralPath $path -Force
    }
}
if ($data -and (Split-Path $data -Parent)) { Remove-Tree $data }
