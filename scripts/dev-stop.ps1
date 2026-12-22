# Stops the Companion started by dev-start.ps1. It finds the process by its PID file or by whatever
# listens on its port, so a restart works even when the PID file is missing.
$dataDir = if ($env:STORYVOICE_DATA_DIR) { $env:STORYVOICE_DATA_DIR } else { Join-Path $env:LOCALAPPDATA "StoryVoice" }
$port = if ($env:STORYVOICE_PORT) { [int]$env:STORYVOICE_PORT } else { 8765 }
$pidFile = Join-Path $dataDir "companion.pid"

function Get-Tree([int]$id) {
    $id
    Get-CimInstance Win32_Process -Filter "ParentProcessId = $id" | ForEach-Object { Get-Tree $_.ProcessId }
}

$candidates = @()
if (Test-Path $pidFile) { $candidates += [int](Get-Content $pidFile) }
$candidates += @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | ForEach-Object { [int]$_.OwningProcess })

$stop = @()
foreach ($id in ($candidates | Sort-Object -Unique)) {
    $process = Get-CimInstance Win32_Process -Filter "ProcessId = $id"
    if (-not $process) { continue }
    if ($process.CommandLine -like "*app.main*") { $stop += Get-Tree $id; continue }
    # The venv python.exe is a launcher; the server is its child.
    $parent = Get-CimInstance Win32_Process -Filter "ProcessId = $($process.ParentProcessId)"
    if ($parent -and $parent.CommandLine -like "*app.main*") { $stop += Get-Tree $parent.ProcessId }
}

$stop = @($stop | Sort-Object -Unique)
foreach ($id in $stop) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
# Saved audio goes when the Companion stops, even if it was killed rather than shut down.
Remove-Item -Recurse -Force (Join-Path $dataDir "cache") -ErrorAction SilentlyContinue
if ($stop.Count -gt 0) { "Companion stopped." } else { "Companion was not running." }
if (Test-Path $pidFile) { Remove-Item $pidFile }
