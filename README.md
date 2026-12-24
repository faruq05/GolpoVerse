<p align="center"><img src="docs/brand/logo-full.png" alt="GolpoVerse: Read · Listen · Feel" width="520" /></p>

# GolpoVerse

A local-first AI story reader that narrates Bengali and English text with context-aware
delivery. Everything runs on your own PC. See [PROJECT.md](PROJECT.md) for the blueprint and
[docs/DEVELOPMENT_STATUS.md](docs/DEVELOPMENT_STATUS.md) for progress.

**Current state:** Phases 0 to 5: paste a story into the local web page and listen to it. Work runs as
background jobs that survive a page refresh (until the Companion restarts).
There is no browser extension or installer yet.

## Run the Companion

Needs Windows 11, Python 3.12, and [Ollama](https://ollama.com/download) with a model:

```powershell
ollama pull qwen3.5:4b
.\scripts\setup-speech.ps1
.\scripts\start-app.ps1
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
| `POST http://127.0.0.1:8765/api/v1/jobs` | Bearer token | start a story job (202) |
| `GET http://127.0.0.1:8765/api/v1/jobs/{id}` | Bearer token | progress, plan and line states |
| `POST http://127.0.0.1:8765/api/v1/jobs/{id}/cancel` | Bearer token | stop a job |
| `GET http://127.0.0.1:8765/api/v1/jobs/{id}/lines/{n}/audio` | Bearer token | one line's audio, as WAV |
| `POST http://127.0.0.1:8765/api/v1/cancel` | Bearer token | stop every job and the running request |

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

## The web page

`scripts\start-app.ps1` builds it (Node.js 22 or newer), starts the Companion and opens it.
Paste a story, press **Analyze**, then **Generate and play**. Playback starts with the first
line while the rest is still being made. Speed, volume, pause, seek and previous or next line
work at any time. Stop the Companion with `scripts\dev-stop.ps1`.

For UI development: `cd web-ui`, `npm run dev` (with the Companion running), `npm test`. The dev
server is a separate origin, so paste the token from the `auth_token` file when it asks.

## Chrome extension (Phase 6)

`extension/` is a Chrome Manifest V3 extension. Build it with `npm install && npm run build` in
`extension/`, then in Chrome open `chrome://extensions`, turn on Developer mode, choose "Load
unpacked" and pick `extension/dist`. Paste the Companion token on the options page. Select text on
a page and choose "Listen with GolpoVerse". The Companion must be running.

## Code signing policy

The installer is currently **unsigned**, so Windows SmartScreen warns about it. See
[docs/CODE_SIGNING.md](docs/CODE_SIGNING.md). Committer, reviewer and approver: the repository owner.
Privacy: [docs/PRIVACY.md](docs/PRIVACY.md). Nothing is sent to other computers, except the downloads you
ask setup to make.

## Licence

GolpoVerse's code is [MIT](LICENSE). Third-party components keep their own licences:
[THIRD_PARTY_NOTICES.txt](THIRD_PARTY_NOTICES.txt). Built with Llama.

