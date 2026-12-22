# Reports whether this PC has what the StoryVoice Companion needs. Changes nothing.
$root = Split-Path $PSScriptRoot -Parent
$os = Get-CimInstance Win32_OperatingSystem
"Windows : $($os.Caption) $($os.Version)"
"CPU     : $((Get-CimInstance Win32_Processor).Name.Trim())"
"RAM     : {0:N1} GB total, {1:N1} GB free" -f ($os.TotalVisibleMemorySize / 1MB), ($os.FreePhysicalMemory / 1MB)
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    "GPU     : $(nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv,noheader)"
} else {
    "GPU     : nvidia-smi not found"
}
$drive = (Get-Item $root).PSDrive
"Disk    : {0:N1} GB free on {1}:" -f ($drive.Free / 1GB), $drive.Name
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    try {
        $tags = Invoke-RestMethod http://127.0.0.1:11434/api/tags -TimeoutSec 5
        "Ollama  : running, models: $($tags.models.name -join ', ')"
    } catch {
        "Ollama  : installed but not running (start the Ollama app or run 'ollama serve')"
    }
} else {
    "Ollama  : not installed (https://ollama.com/download)"
}
$python = Join-Path $root "companion\.venv\Scripts\python.exe"
if (Test-Path $python) { "Venv    : $(& $python --version)" } else { "Venv    : not created yet (run scripts\dev-start.ps1)" }
