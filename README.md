# GolpoVerse (StoryVoice)

A local-first AI story reader that narrates Bengali and English text with context-aware
delivery. Everything runs on your own PC. See [PROJECT.md](PROJECT.md) for the blueprint and
[docs/DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md) for progress.

**Current state:** Phases 0 to 3: the Companion plans a narration and speaks single lines.
There is no web UI or browser extension yet.

## Run the Companion

Needs Windows 11, Python 3.12, and [Ollama](https://ollama.com/download) with a model:

```powershell
ollama pull qwen3.5:4b
.\scripts\setup-speech.ps1
.\scripts\check-environment.ps1
.\scripts\dev-start.ps1
.\scripts\dev-stop.ps1
```

| Endpoint | Auth | Returns |
| --- | --- | --- |
| `GET http://127.0.0.1:8765/api/v1/health` | none | liveness and version |
| `GET http://127.0.0.1:8765/api/v1/capabilities` | Bearer token | Ollama status and models |
| `POST http://127.0.0.1:8765/api/v1/analysis` | Bearer token | premise, characters, scene, emotional arc |
| `POST http://127.0.0.1:8765/api/v1/plan` | Bearer token | the narration plan, line by line |
| `POST http://127.0.0.1:8765/api/v1/speech` | Bearer token | one line spoken, as WAV |

```powershell
$token = Get-Content "$env:LOCALAPPDATA\StoryVoice\auth_token"
Invoke-RestMethod http://127.0.0.1:8765/api/v1/capabilities -Headers @{ Authorization = "Bearer $token" }
```

`analysis` and `plan` take `{"text": "..."}` (UTF-8, at most 20,000 characters). `speech` takes
`text` (at most 400), `language` (`auto`, `bn`, `en`), `gender` (`female`, `male`), `emotion`
and `speed` (0.6 to 1.8).

Settings are environment variables: `STORYVOICE_PORT`, `STORYVOICE_DATA_DIR`,
`STORYVOICE_LLM_MODEL`, `STORYVOICE_OLLAMA_URL` (loopback only), `STORYVOICE_LOG_LEVEL`.

## Tests

```powershell
cd companion
.venv\Scripts\python -m pytest              # no Ollama needed
.venv\Scripts\python -m pytest -m ollama -s # sends one Bengali and one English passage to the model
```
