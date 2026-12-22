# Stops the Companion started by dev-start.ps1 (and only that process tree).
$dataDir = if ($env:STORYVOICE_DATA_DIR) { $env:STORYVOICE_DATA_DIR } else { Join-Path $env:LOCALAPPDATA "StoryVoice" }
$pidFile = Join-Path $dataDir "companion.pid"
if (-not (Test-Path $pidFile)) { "Companion is not running (no PID file)."; exit 0 }

$id = [int](Get-Content $pidFile)
$process = Get-CimInstance Win32_Process -Filter "ProcessId = $id"
if ($process -and $process.CommandLine -like "*app.main*") {
    # The venv python.exe is a launcher; the server is its child.
    Get-CimInstance Win32_Process -Filter "ParentProcessId = $id" |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
    "Companion stopped."
} else {
    "Companion was not running (stale PID file)."
}
Remove-Item $pidFile
