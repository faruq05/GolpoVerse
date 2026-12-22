# Downloads the svara voice (about 2 GB, Apache-2.0) and its audio decoder (50 MB, MIT)
# and registers the voice in Ollama. Safe to run again.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$modelDir = if ($env:STORYVOICE_MODEL_DIR) { $env:STORYVOICE_MODEL_DIR } else {
    Join-Path $(if ($env:STORYVOICE_DATA_DIR) { $env:STORYVOICE_DATA_DIR } else { Join-Path $env:LOCALAPPDATA "StoryVoice" }) "models"
}
$name = if ($env:STORYVOICE_SPEECH_MODEL) { $env:STORYVOICE_SPEECH_MODEL } else { "storyvoice-svara" }

function Get-ModelFile($url, $path) {
    if (Test-Path $path) { "Already there: $path"; return }
    New-Item -ItemType Directory -Force (Split-Path $path) | Out-Null
    "Downloading $url"
    Invoke-WebRequest $url -OutFile "$path.part" -UseBasicParsing
    Move-Item "$path.part" $path
}

Get-ModelFile "https://huggingface.co/onnx-community/snac_24khz-ONNX/resolve/main/onnx/decoder_model.onnx" (Join-Path $modelDir "snac\decoder_model.onnx")

if ((ollama list | Select-String -SimpleMatch "${name}:") -eq $null) {
    $voiceDir = Join-Path $modelDir "svara"
    $gguf = Join-Path $voiceDir "svara-v1.Q4_K_M.gguf"
    Get-ModelFile "https://huggingface.co/mradermacher/svara-tts-v1-GGUF/resolve/main/svara-tts-v1.Q4_K_M.gguf" $gguf
    $modelfile = Join-Path $voiceDir "Modelfile"
    Set-Content $modelfile -Encoding ascii -Value @("FROM $gguf", "TEMPLATE {{ .Prompt }}", "PARAMETER stop <custom_token_2>")
    $ErrorActionPreference = "Continue"  # ollama writes progress to stderr
    ollama create $name -f $modelfile
    if ($LASTEXITCODE -ne 0) { throw "ollama create failed" }
}
"Speech is ready. Ollama model: $name. Model folder: $modelDir"
