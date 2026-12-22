# Development status

Last updated: 2026-12-22

## Current phase

Phases 0, 1 and 2 are done. Phase 3 (speech adapters and voice router) has not started.

## Completed

**Phase 0:** hardware report, LLM and speech benchmarks, test corpus, license review.

**Phase 1:** Companion on 127.0.0.1, health and capabilities, token, Origin and Host checks,
Ollama client, Windows scripts.

**Phase 2:** narration-plan schemas, Bengali/English language detection, offset-based
segmentation, section-by-section story analysis with carried context, per-line narration
planning with validation and at most 3 attempts, `POST /api/v1/analysis` and
`POST /api/v1/plan`, request size limit, one story at a time, sample plans and
[evaluation notes](EVALUATION.md).

**Voice:** the owner chose svara-TTS as the main voice. It is not integrated into the
Companion yet; `model-benchmarks/render_plan.py` reads a plan aloud for evaluation.

## Remaining

- **Owner:** listen to the two story recordings.
- Phase 3: svara adapter, fallback voices, voice router, language and male/female choice.
- Phases 4 onwards.

## Files

- Added in Phase 2: `companion/app/intelligence/`, `companion/app/speech/language_detector.py`,
  `companion/app/schemas/{narration,requests}.py`, `companion/app/api/narration.py`, two test
  files, `model-benchmarks/{plan_samples,render_plan}.py`, two story texts, `docs/samples/`,
  `docs/EVALUATION.md`.

## Commands run

- `python -m pytest`, `python -m pytest -m ollama -s`
- `python plan_samples.py`, `python render_plan.py ../docs/samples/plan_{bn,en}.json`
- `scripts\dev-start.ps1`, `dev-stop.ps1`; Phase 0 benchmark commands as before

## Tests passed

- 58 unit and API tests.
- `POST /api/v1/plan` against the running Companion and the real model.

## Tests failed

- None of the automated tests. Model misses are in [EVALUATION.md](EVALUATION.md).

## Bugs found and solved

- The model left optional plan fields empty, so every speaker was `narrator`: all fields are
  now required in the schema sent to it.
- The emotion was chosen before the subtext was written: field order changed.
- Sentences inside one quote were split apart: quotes are now kept whole.
- svara ran away on one line: retry guard in `render_plan.py`.

## Known limitations

- No speech in the Companion, web UI or extension yet.
- Stories are limited to 20,000 characters and the request blocks until the plan is ready
  (about 35 s for a short story once the model is loaded). Background jobs are Phase 5.
- No rate limit beyond one story at a time.
- Speaker attribution is weak; see EVALUATION.md.
- svara is slower than real time on this GPU.
- A first model load can take over 4 minutes.

## Next exact task

Phase 3, step 1: the TTS adapter interface in `companion/app/speech/adapters/`, then the svara
adapter (Ollama plus SNAC) with the too-long-take guard from `model-benchmarks/render_plan.py`.
