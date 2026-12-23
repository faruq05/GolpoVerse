# Starts the Companion if needed, then opens the StoryVoice page with this computer's token.
$ErrorActionPreference = "Stop"
$port = if ($env:STORYVOICE_PORT) { [int]$env:STORYVOICE_PORT } else { 8765 }
$data = Join-Path $env:LOCALAPPDATA "StoryVoice"
& (Join-Path $PSScriptRoot "start.ps1")
if ($LASTEXITCODE -ne 0) {
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.MessageBox]::Show("StoryVoice could not start. Run setup again from the Start menu, or read the log in $data\logs.", "StoryVoice") | Out-Null
    exit 1
}
$token = (Get-Content (Join-Path $data "auth_token") -Raw).Trim()
Start-Process "http://127.0.0.1:$port/#token=$token"
