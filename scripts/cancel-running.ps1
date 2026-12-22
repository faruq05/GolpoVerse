# Stops the story or line the Companion is busy with, so the next Analyze or Generate can run.
$dataDir = if ($env:STORYVOICE_DATA_DIR) { $env:STORYVOICE_DATA_DIR } else { Join-Path $env:LOCALAPPDATA "StoryVoice" }
$port = if ($env:STORYVOICE_PORT) { $env:STORYVOICE_PORT } else { "8765" }
$token = (Get-Content (Join-Path $dataDir "auth_token") -Raw).Trim()
$reply = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:$port/api/v1/cancel" -Headers @{ Authorization = "Bearer $token" } -ContentType "application/json" -Body "{}"
if ($reply.cancelled) { "Cancelled the running work." } else { "Nothing was running." }
