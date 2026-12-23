# Stops the GolpoVerse Companion. Only the installed StoryVoiceCompanion.exe is stopped, never another
# program that happens to use the port.
$ErrorActionPreference = "Continue"
$app = Split-Path $PSScriptRoot -Parent
$exe = Join-Path $app "companion\StoryVoiceCompanion.exe"
$port = if ($env:STORYVOICE_PORT) { [int]$env:STORYVOICE_PORT } else { 8765 }
$data = Join-Path $env:LOCALAPPDATA "StoryVoice"
$pidFile = Join-Path $data "companion.pid"

$ids = @()
if (Test-Path $pidFile) { $ids += [int](Get-Content $pidFile -Raw) }
$ids += (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue).OwningProcess
foreach ($id in ($ids | Select-Object -Unique)) {
    $process = Get-Process -Id $id -ErrorAction SilentlyContinue
    if ($process -and $process.Path -eq $exe) { Stop-Process -Id $id -Force }
}
Remove-Item $pidFile -ErrorAction SilentlyContinue
"GolpoVerse Companion stopped."
