# Development status

Last updated: 2026-12-22

## Current phase

Phases 0 to 3 are done. Phase 4 (web UI) has not started.

## Completed

**Phase 0:** hardware report, LLM and speech benchmarks, test corpus, license review.

**Phase 1:** Companion on 127.0.0.1, health and capabilities, token, Origin and Host checks,
Ollama client, Windows scripts.

**Phase 2:** narration-plan schemas, Bengali/English language detection, offset-based
segmentation, section-by-section story analysis with carried context, per-line narration
planning with validation and at most 3 attempts, `POST /api/v1/analysis` and
`POST /api/v1/plan`, request size limit, one story at a time, sample plans and
[evaluation notes](EVALUATION.md).

**Phase 3:** speech adapter interface, svara adapter (Ollama plus ONNX decoder on the GPU,
emotion tags, retry for over-long takes), voice router, language and male/female choice,
speed control, silence trimming, `POST /api/v1/speech`, speech status in capabilities,
`scripts/setup-speech.ps1`.

## Remaining

- **Owner:** check the speed samples.
- Phase 4: web UI. The owner asked for audio controls: speed, volume, pause and resume,
  seek and line skipping.
- Phases 5 onwards.

## Files

- Added in Phase 2: `companion/app/intelligence/`, `companion/app/speech/language_detector.py`,
  `companion/app/schemas/{narration,requests}.py`, `companion/app/api/narration.py`, two test
  files, `model-benchmarks/{plan_samples,render_plan}.py`, two story texts, `docs/samples/`,
  `docs/EVALUATION.md`.

## Commands run

- `scripts\setup-speech.ps1`, `dev-start.ps1`, `dev-stop.ps1`
- `python -m pytest`, `python render_plan.py PLAN.json female 1.25`

## Tests passed

- 69 unit and API tests.
- `POST /api/v1/speech` against the running Companion, decoder on DirectML.

## Tests failed

- None of the automated tests.

## Bugs found and solved

- Audio decoding on the CPU took about half as long as the audio itself: moved to the GPU.
- Long planned pauses and silent clip ends made narration drag: capped and trimmed.

## Known limitations

- svara is still slower than real time; only one line at a time through the API.
- svara has emotion tags for happy, sad, anger and fear only; pace, intensity and emphasis
  from the plan are not applied.
- One voice engine. If it is missing there is no fallback, and the API says why.
- Speaker attribution in plans is weak; see EVALUATION.md.
- No web UI or extension yet.

## Next exact task

Phase 4, step 1: create `web-ui/` with React and Vite, decide how it receives the API token,
then the story box and Analyze button against `POST /api/v1/plan`.
