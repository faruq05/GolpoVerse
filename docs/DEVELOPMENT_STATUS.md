# Development status

Last updated: 2026-12-22

## Current phase

Phases 0 to 5 are done. Phase 6 (Chrome extension) has not started.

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

**Phase 4:** React and Vite page in `web-ui/`, served by the Companion: story input, analysis,
narration plan, language and narrator choice, line-by-line generation with playback while the
rest is made, speed, volume, pause, seek, previous and next line, stop, retry, model-readiness
messages, `scripts/start-app.ps1`.

**Phase 5:** background jobs (`app/jobs/manager.py`): one job at a time, planning and speech
interleaved so the first line is ready after the first planned batch, per-line retry (3 attempts)
with a failed line not stopping the job, cancel for queued and running jobs, audio kept in memory
within a budget (`STORYVOICE_JOB_CACHE_MINUTES`, default 60) and finished jobs forgotten after
`STORYVOICE_JOB_TTL_MINUTES` (default 120). The page starts a job, polls it once a second, downloads
each line's audio as it is made, and resumes after a refresh. Progress is polled, not pushed:
no WebSocket yet, which the blueprint allowed as an alternative.

## Remaining

- **Owner:** try a long story and judge the wait and the voices.
- Jobs are lost when the Companion restarts; no audio cache on disk yet.
- Phase 6 (Chrome extension), then Phase 7 (installer) and Phase 8 (release).

## Files

- Added in Phase 2: `companion/app/intelligence/`, `companion/app/speech/language_detector.py`,
  `companion/app/schemas/{narration,requests}.py`, `companion/app/api/narration.py`, two test
  files, `model-benchmarks/{plan_samples,render_plan}.py`, two story texts, `docs/samples/`,
  `docs/EVALUATION.md`.

## Commands run

- `scripts\start-app.ps1`, `dev-stop.ps1`
- `python -m pytest` (in `companion`), `npm run build` and `npm test` (in `web-ui`)

## Tests passed

- 71 Python tests, 6 web tests, TypeScript check.
- In the built-in browser against the real models: an English and a Bangla story analysed and
  played; pause, speed, volume, seek, next line, click a line; stop and generate the rest; a Hindi
  line skipped with a reason; one simulated failed line, then retried; 375 px wide layout.

## Tests failed

- None of the automated tests.

## Bugs found and solved

- After "Stop generating" the player waited for lines that would never come.

## Known limitations

- Making audio is slower than playing it, so playback can pause between lines.
- Analysis is one request: very long stories may take many minutes and the browser can give up.
  Background jobs (Phase 5) solve this.
- Stopping only stops after the line being made; the Companion finishes that one.
- Generated audio lives in the page: reloading loses it.
- One voice engine; speaker attribution and emotion choice are still weak (EVALUATION.md).
- The Paste button and the dev server's page were not tried by hand.

## Next exact task (after Phase 5)

Phase 5, step 1: `POST /api/v1/jobs` with a background queue for planning and speech, then job
status and segment audio endpoints.
