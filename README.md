# GolpoVerse (StoryVoice)

A local-first AI story reader that narrates Bengali and English text with context-aware
delivery. Everything runs on your own PC. See [PROJECT.md](PROJECT.md) for the blueprint and
[docs/DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md) for progress.

**Current state:** Phase 0 (feasibility) and Phase 1 (Companion backend skeleton).
There is no story analysis endpoint, speech integration, web UI or browser extension yet.

## Run the Companion

Needs Windows 11, Python 3.12, and [Ollama](https://ollama.com/download) with a model:

```powershell
ollama pull qwen3.5:4b
.\scripts\check-environment.ps1
.\scripts\dev-start.ps1
.\scripts\dev-stop.ps1
```

| Endpoint | Auth | Returns |
| --- | --- | --- |
| `GET http://127.0.0.1:8765/api/v1/health` | none | liveness and version |
| `GET http://127.0.0.1:8765/api/v1/capabilities` | Bearer token | Ollama status and models |

```powershell
$token = Get-Content "$env:LOCALAPPDATA\StoryVoice\auth_token"
Invoke-RestMethod http://127.0.0.1:8765/api/v1/capabilities -Headers @{ Authorization = "Bearer $token" }
```

Settings are environment variables: `STORYVOICE_PORT`, `STORYVOICE_DATA_DIR`,
`STORYVOICE_LLM_MODEL`, `STORYVOICE_OLLAMA_URL` (loopback only), `STORYVOICE_LOG_LEVEL`.

## Tests

```powershell
cd companion
.venv\Scripts\python -m pytest              # no Ollama needed
.venv\Scripts\python -m pytest -m ollama -s # sends one Bengali and one English passage to the model
```
