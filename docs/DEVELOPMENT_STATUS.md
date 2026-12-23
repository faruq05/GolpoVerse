# Development status

Last updated: 2026-12-22

## Current phase

Phases 0 to 5 are done. Phase 6 (Chrome extension) is built; the live load test in Chrome is still to do by hand.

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

**Phase 6:** Chrome MV3 extension in `extension/`. A context menu "Listen with StoryVoice" on a
selection sends the text to the Companion (`POST /api/v1/jobs`) with the token from the options page,
then opens a player window that polls the job, fetches each line's WAV, pads it with the planned
pauses and plays it with play/pause, speed, seek, previous/next, and stop. The extension has a
fixed id (`cojdcmggahgcjhfikfpoahdeganmefll`) so the Companion allows only its origin
(`EXTENSION_ORIGIN` in `companion/app/config.py`). Offline, token, empty and over-long
selections each get a message and, where useful, a Retry or Options button. The player keeps
its own state, so it keeps playing when the user changes tabs. Extension and Companion must
share major.minor version, checked on the options page.

Tested: 78 Python tests (one new for the extension origin); `npm run build` in `extension/`
type checks and bundles; the player and options pages were run in the built-in browser against
the real Companion (job of two lines finished, Play moved the time forward, Test connection
reported a match). Not done: loading the unpacked extension in Chrome itself, which this machine
could not do (see Known limitations).

## Expressive narration (added during Phase 6)

Done:

- Speech-ready text (`app/speech/text.py`, `numbers.py`), separate from the displayed text: markup,
  links, citation marks and decorative lines are left out; Dr., Mr., e.g. and similar, money, percent,
  clock times and years after "in/since/by" are spelled for English; currency, percent and times get
  Bengali words. Colons, semicolons, dashes and ellipses become pauses.
- Delivery (`app/speech/delivery.py`): emotion tag only at intensity 0.35 or more, pace applied to the
  audio (0.9 to 1.1), pauses adjusted to how each line ends and to paragraph ends.
- The planner prompt asks for emotion from context, subtext and sarcasm.

What svara cannot do: pitch, emphasis, style, more than four emotion tags (happy, sad, anger, fear),
or distinct voices per character beyond male and female. Tense, sarcastic and tender lines get no tag.

Remaining: Bengali numbers in words, word-level handling of mixed Bengali and English, a softer
delivery for thoughts, a longer expressive test set (long stories with changing emotions).

Tests: 91 Python tests pass. Two sample stories were planned and rendered with the local models.
Nobody has judged the audio by ear yet.

## Phase 7: installer (built and tested on this PC)

Done:

- Companion packaged with PyInstaller (`packaging/build-companion.ps1`).
- Inno Setup installer (`packaging/StoryVoice.iss`, built by `packaging/build-installer.ps1`): per-user,
  no administrator rights; optional voice setup (on by default); optional start at sign-in (off by default);
  Start menu items for Open, Start, Stop and Set up again; uninstall asks before removing models and data
  (default No).
- Scripts installed with the app: `start.ps1`, `stop.ps1` (stops only the installed program), `open.ps1`,
  `setup.ps1` (finds Ollama, starts it, pulls the language model, runs `setup-speech.ps1`).
- Tested on this PC: silent install; start, second start, stop; setup reports Ollama, the language model and
  the voice ready; the installed Companion reports speech ready and serves the page; start-at-sign-in
  added and removed; uninstall with No keeps the models; upgrade 0.1.0 to 0.1.1 keeps user files.
- Guide: `docs/INSTALL.md`.

Not tested: a clean Windows PC with no Ollama, no earlier StoryVoice, and the uninstall answer Yes.
During testing one link in `%LOCALAPPDATA%\StoryVoice\models` broke and could not be removed; the
models in the repository were not affected. The cause of that one link was not found, so the uninstall
path to delete data needs a clean-PC test before release.

Decisions from the owner: no start at login by default; models kept on uninstall, with an optional removal.

## Remaining

- Clean-PC test of install, setup and uninstall (answer Yes to removing data).
- Phase 8: release and publishing.

## Phase 7 (started): model verification

Done:

- Checksums for the two speech files (`app/speech/model_files.py`): the SNAC decoder and the svara
  GGUF. The voice reports the decoder as damaged if it changes.
- `scripts/setup-speech.ps1` checks each file's SHA-256 and downloads again when it differs, so a
  bad download is never kept.
- Verified on this machine: the decoder matches, and setup reports speech ready.

Packaging spike (`packaging/`): the Companion builds with PyInstaller into one folder with the page
in `web\`. The packaged program starts, reports Ollama and speech ready, and serves the page (tested on
port 8766). `STORYVOICE_PORT` is read from the environment.

Decisions from the owner: Companion does not start at login by default; uninstall keeps the models by
default, with an optional checkbox to remove models and data.

Not yet: the installer itself (packaging, launch at login, uninstall, upgrade tests). That needs a
packaging decision first. Next milestone: PyInstaller (one folder) for the Companion, then an Inno
Setup installer that runs the dependency checks and the model setup.

## Remaining

- **Owner:** try a long story and judge the wait and the voices.
- Jobs are lost when the Companion restarts; no audio cache on disk yet.
- Phase 6: load `extension/dist` unpacked in Chrome, select text on a normal page, and check the
  player. Then Phase 7 (installer) and Phase 8 (release).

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
- Extension: could not start a Chromium with the unpacked extension on this machine. The Playwright
  Chromium fails to start (side-by-side config error) and Edge and Chrome did not load it. The
  context menu, service worker and selection capture are untested in a real browser.
- Extension: the player polls, so a Companion restart shows an error rather than resuming.

## Next exact task (Phase 8)

Load `extension/dist` as an unpacked extension in Chrome (or Edge), run the Companion with
`scripts\start-app.ps1`, paste the token on the options page, select a sentence on a web page and
use the context menu. Report what the player shows. Then Phase 7.
