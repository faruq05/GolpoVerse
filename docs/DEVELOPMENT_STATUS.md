# Development status

Last updated: 2026-12-22

## Current phase

Phase 0 and Phase 1 are done. Phase 2 has not started.

## Completed

**Phase 0**
- Hardware report, LLM benchmark (3 models), speech benchmark (4 engines), test corpus,
  license review, initial model selection.
- Exit criteria: a local LLM runs; Bengali and English speech paths generate audio; license
  limits are written down.

**Phase 1**
- Python 3.12 project, `/api/v1/health`, `/api/v1/capabilities`, configuration, JSON logging,
  token authentication, Origin and Host checks, Ollama client, Windows start/stop/check scripts.
- Exit criteria: Companion starts on 127.0.0.1; health works; Ollama is queried from the
  backend; inference goes only to loopback.

## Remaining

- **Owner:** listen to the two male voice samples and the svara emotion samples.
- Expressive voice feasibility test done (`model-benchmarks/svara_test.py`, 8 of 8 lines
  generated on the GPU, slower than real time).
- Voice choice (language, male or female): adapters and router in Phase 3, controls in Phase 4.
- Phase 2 onwards.

## Files

- New: `companion/`, `scripts/`, `model-benchmarks/`, `docs/`, `.gitignore`, `README.md` (rewritten).
- `StoryVoice_Project_Blueprint.md` was renamed to `PROJECT.md`, content unchanged.

## Commands run

- `ollama pull qwen3.5:4b`, `ollama pull gemma4:e2b`
- `python llm_benchmark.py gemma4:e2b qwen3.5:4b` (and `llama3.2:3b` earlier)
- `python tts_benchmark.py tiny-swara|piper-bn|mms-ben|kokoro`
- `python -m pytest`, `python -m pytest -m ollama -s`
- `scripts\check-environment.ps1`, `dev-start.ps1`, `dev-stop.ps1`

## Tests passed

- 19 unit and API tests.
- 2 live tests: `qwen3.5:4b` answered one Bengali and one English passage.
- Scripts: start, health, capabilities, 401 without token, loopback-only listener, stop.
- `dev-start.ps1` on a clean copy, including creating the virtual environment.

## Tests failed

- None of the automated tests. Model weak spots are in [MODEL_SELECTION.md](MODEL_SELECTION.md).

## Bugs found and solved

- None in the Companion code.

## Known limitations

- No story analysis, speech integration, web UI or extension.
- No request size limit or rate limit yet (there are no POST endpoints).
- Only one short line per female voice has been judged by ear.
- Kokoro is slower than real time on this CPU.
- The LLM labels mixed Bengali-English text as Bengali.
- A first model load can take over 4 minutes; Phase 2 needs long timeouts and a loading state.
- Starlette warns that `TestClient` with `httpx` is deprecated.

## Next exact task

Phase 2, step 1: define the Pydantic narration-plan schema in
`companion/app/schemas/narration.py` (PROJECT.md section 5.6), then the language detector
interface with tests against `model-benchmarks/test-corpus/corpus.json`.
