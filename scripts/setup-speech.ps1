# Downloads the svara voice (about 2 GB, Apache-2.0) and its audio decoder (50 MB, MIT)
# and registers the voice in Ollama. Safe to run again.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$modelDir = if ($env:STORYVOICE_MODEL_DIR) { $env:STORYVOICE_MODEL_DIR } else {
    Join-Path $(if ($env:STORYVOICE_DATA_DIR) { $env:STORYVOICE_DATA_DIR } else { Join-Path $env:LOCALAPPDATA "StoryVoice" }) "models"
}
$name = if ($env:STORYVOICE_SPEECH_MODEL) { $env:STORYVOICE_SPEECH_MODEL } else { "storyvoice-svara" }

function Get-ModelFile($url, $path, $sha256) {
    # A file is kept only if its SHA-256 matches; anything else is downloaded again.
    if (Test-Path $path) {
        if ((Get-FileHash $path -Algorithm SHA256).Hash -eq $sha256) { "Verified: $path"; return }
        "Damaged or changed, downloading again: $path"
        Remove-Item $path -Force
    }
    New-Item -ItemType Directory -Force (Split-Path $path) | Out-Null
    "Downloading $url"
    Invoke-WebRequest $url -OutFile "$path.part" -UseBasicParsing
    if ((Get-FileHash "$path.part" -Algorithm SHA256).Hash -ne $sha256) {
        Remove-Item "$path.part" -Force
        throw "Download of $url does not match its checksum. Try again later."
    }
    Move-Item "$path.part" $path -Force
}

Get-ModelFile "https://huggingface.co/onnx-community/snac_24khz-ONNX/resolve/f317cdff7efb7b2a63148c9e68bbb0320fe629a1/onnx/decoder_model.onnx" (Join-Path $modelDir "snac\decoder_model.onnx") "9E2991FCE96C3B49C508304E656052F4F6B860FE8432164FCD976EEE195FD4F0"

if ((ollama list | Select-String -SimpleMatch "${name}:") -eq $null) {
    $voiceDir = Join-Path $modelDir "svara"
    $gguf = Join-Path $voiceDir "svara-v1.Q4_K_M.gguf"
    Get-ModelFile "https://huggingface.co/mradermacher/svara-tts-v1-GGUF/resolve/97a29a804ce4e369efa7a16bb4cf9e309300aa3e/svara-tts-v1.Q4_K_M.gguf" $gguf "1326A7EA31DC44AC85BCD3726405D715B72619496E23D5D031A1DE6FF2A6A496"
    $modelfile = Join-Path $voiceDir "Modelfile"
    # A relative path, so a user name with non-English letters cannot break it.
    Set-Content $modelfile -Encoding ascii -Value @("FROM ./svara-v1.Q4_K_M.gguf", "TEMPLATE {{ .Prompt }}", "PARAMETER stop <custom_token_2>")
    $ErrorActionPreference = "Continue"  # ollama writes progress to stderr
    ollama create $name -f $modelfile
    if ($LASTEXITCODE -ne 0) { throw "ollama create failed" }
}
"Speech is ready. Ollama model: $name. Model folder: $modelDir"
