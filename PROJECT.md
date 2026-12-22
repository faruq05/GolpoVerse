# StoryVoice --- Project Blueprint

## Local-First AI Story Reader with Expressive, Context-Aware Narration

**Document purpose:** Product brief, architecture specification,
workflow, implementation roadmap, and development guardrails for Claude
Code or another coding agent.

**Target platform:** Windows 11\
**Primary distribution:** Chrome Web Store extension + separate Windows
Companion installer\
**Initial languages:** Bengali (Bangla) and English, with automatic
detection and mixed-language support\
**Cost objective:** No paid APIs, subscriptions, or mandatory cloud
inference. All AI inference and speech generation run locally after
models and dependencies have been downloaded.

------------------------------------------------------------------------

# 1. Product Vision

StoryVoice is not a conventional text-to-speech reader.

It is a local-first AI audiobook and reading companion that understands
a passage or story before narrating it. It should infer the meaning,
context, characters, emotional subtext, narrative progression, and
dialogue intent, then produce a narration plan that guides speech
generation.

The desired experience is:

1.  The user selects text on a webpage.
2.  The user chooses **Listen with StoryVoice**.
3.  StoryVoice Companion receives the selected text on the user's own
    PC.
4.  The AI analyzes the story and its context.
5.  The system creates narration instructions for each segment.
6.  A language-aware speech router selects a suitable local TTS model
    and voice.
7.  Audio is generated in chunks and played through a compact floating
    player.
8.  The user can continue browsing while listening.

A standalone web UI must be developed first so that story understanding
and voice quality can be tested before building the browser extension.

## 1.1 Core product promise

**Understand the story. Understand how it should feel. Then tell it
aloud.**

Example:

> "I'm perfectly fine," she said, forcing a smile.

A basic TTS engine may read the sentence neutrally. StoryVoice should
infer that the character may be concealing sadness and should choose a
restrained, subdued delivery---provided the voice model can express that
distinction.

The system must not rewrite the original text. AI analysis informs
delivery, not story content.

## 1.2 Product principles

-   Local-first: no external inference server or paid API.
-   Context-aware: interpret passages in the context of the larger
    story.
-   Emotion-aware: infer subtext, dialogue intent, tension, sarcasm,
    sadness, excitement, and emotional changes.
-   Multilingual: Bengali and English first; architecture must allow
    additional languages.
-   Mixed-language aware: support Bengali-English code-switching within
    a paragraph or sentence where possible.
-   Model-agnostic: language models and TTS engines must be replaceable
    through adapters.
-   Incremental playback: begin playing generated segments while later
    segments are generated.
-   Privacy-conscious: selected text remains on the user's PC.
-   Honest capability reporting: never claim that a TTS model supports
    emotion controls it does not actually implement.

------------------------------------------------------------------------

# 2. Scope

## 2.1 MVP scope

The first working milestone is a local web application:

-   Paste or enter a story.
-   Detect language automatically.
-   Analyze story-level context.
-   Identify characters, narrative perspective, scene, and emotional
    progression.
-   Split the text into logical narration segments.
-   Produce structured narration instructions per segment.
-   Route each segment to an appropriate local voice model.
-   Let the user choose the language (automatic, Bangla or English) and a
    male or female voice.
-   Generate audio locally.
-   Play the audio in a web player.
-   Support play, pause, resume, stop, seek, speed, and segment
    navigation.
-   Audio controls (owner request): speaking speed, volume, pause and
    resume, seek and line skipping.
-   Display the narration plan for inspection and debugging.

The MVP should initially support Bengali and English. It should identify
unsupported languages and provide a clear fallback instead of silently
selecting an unsuitable voice.

## 2.2 Later scope

-   Chrome Extension (Manifest V3).
-   Right-click context menu and text selection capture.
-   Floating player that remains usable while the user changes tabs.
-   Reading progress and preferences.
-   Optional voice profiles and character voice assignment.
-   PDF and reader-view integrations where technically possible.
-   Additional languages and voice models.
-   Windows installer and model manager.
-   Optional local startup and background operation.

## 2.3 Explicit non-goals for the first MVP

-   Cloud-hosted AI inference.
-   Paid speech or LLM APIs.
-   Automatic rewriting, summarizing, or translating of the source text.
-   Voice cloning without explicit user-provided voice material and
    appropriate consent.
-   Guaranteed human-level acting from a model that does not support
    expressive controls.
-   Full-book ingestion before chunked narration has been proven
    reliable.

------------------------------------------------------------------------

# 3. High-Level Architecture

StoryVoice consists of three independently maintainable products:

1.  **StoryVoice AI** --- story understanding, narration planning,
    language detection, voice routing, and speech generation.
2.  **StoryVoice Companion** --- Windows application, local API, process
    management, local storage, and model management.
3.  **StoryVoice Extension** --- browser selection capture, context
    menu, connection management, and playback interface.

The Chrome Extension is a client. It does not host or run the AI models.

``` text
+---------------------------------------------------------+
|                    CHROME BROWSER                       |
|                                                         |
|  Selected webpage text                                  |
|        |                                                |
|        v                                                |
|  StoryVoice Extension (Manifest V3)                     |
|  - selection capture                                    |
|  - context menu                                         |
|  - extension UI / floating player                       |
|  - playback controls                                    |
+----------------------------+----------------------------+
                             |
                   Authenticated localhost
                   HTTP / WebSocket as needed
                             |
                             v
+---------------------------------------------------------+
|              STORYVOICE COMPANION (WINDOWS)             |
|                                                         |
|  Local API: FastAPI                                     |
|  - health and readiness                                 |
|  - job creation/status/cancel                            |
|  - narration and audio endpoints                        |
|  - authentication and origin validation                 |
|                                                         |
|  +--------------------+                                 |
|  | Story Intelligence |                                 |
|  | - story analyzer   |                                 |
|  | - context manager  |                                 |
|  | - emotion analysis |                                 |
|  | - narration plan   |                                 |
|  +---------+----------+                                 |
|            |                                            |
|            v                                            |
|  +--------------------+                                 |
|  | Language / Voice   |                                 |
|  | Router             |                                 |
|  | - language detect  |                                 |
|  | - segment routing  |                                 |
|  | - voice selection  |                                 |
|  +---------+----------+                                 |
|            |                                            |
|            v                                            |
|  +--------------------+                                 |
|  | Local TTS Adapters |                                 |
|  | - Bengali model    |                                 |
|  | - English model    |                                 |
|  | - future models    |                                 |
|  +---------+----------+                                 |
|            |                                            |
|            v                                            |
|  +--------------------+                                 |
|  | Audio Pipeline     |                                 |
|  | - chunk generation |                                 |
|  | - normalization    |                                 |
|  | - queue management |                                 |
|  | - audio delivery   |                                 |
|  +--------------------+                                 |
|                                                         |
|  Ollama / local LLM runtime                             |
|  Local TTS model files                                  |
|  SQLite preferences and job metadata                    |
+---------------------------------------------------------+
```

## 3.1 Local network boundary

The Companion API should bind only to:

``` text
127.0.0.1
```

A suggested development port is:

``` text
http://127.0.0.1:8765
```

Ollama commonly exposes its local API on port `11434`. The browser
extension must communicate with the Companion API, not directly with
Ollama or the TTS runtime.

Do not bind the Companion to `0.0.0.0`. Do not expose model runtimes
directly to arbitrary webpages.

------------------------------------------------------------------------

# 4. Technology Stack

The following is the recommended starting stack. Exact model and library
choices must be verified and benchmarked before being locked.

  -----------------------------------------------------------------------
  Layer                   Recommended technology  Responsibility
  ----------------------- ----------------------- -----------------------
  Local LLM runtime       Ollama                  Run story-understanding
                                                  models locally

  Backend                 Python + FastAPI        Local API and
                                                  orchestration

  Data validation         Pydantic                Validate requests and
                                                  structured model
                                                  outputs

  Frontend                React + Vite +          MVP web UI and
                          TypeScript              Companion UI

  Browser extension       Chrome Manifest V3,     Capture selected text
                          TypeScript/JavaScript   and control playback

  Local database          SQLite                  Settings, jobs, reading
                                                  progress, model
                                                  metadata

  Audio processing        FFmpeg                  Convert, concatenate,
                                                  normalize, inspect
                                                  audio

  Language detection      Local language-ID       Detect language at
                          library plus            segment level
                          script/segment          
                          heuristics              

  Packaging               Windows installer       Install and update
                          tooling, selected later Companion

  Testing                 pytest, frontend tests, Reliability and
                          extension integration   regression checks
                          tests                   
  -----------------------------------------------------------------------

## 4.1 Why Python and FastAPI

-   Strong local AI and ML ecosystem.
-   Straightforward integration with Ollama and local TTS libraries.
-   FastAPI provides typed HTTP endpoints and WebSocket support.
-   Pydantic provides validation for narration-plan JSON.
-   Python makes it easier to benchmark and swap speech models.

## 4.2 Why React and Vite

-   Fast development of the paste-to-play MVP.
-   Reusable player components can later be adapted for the extension.
-   TypeScript helps keep API contracts consistent.
-   The web UI is useful for debugging model output independently of
    Chrome.

------------------------------------------------------------------------

# 5. AI and Narration Pipeline

The AI pipeline is the core of StoryVoice. Keep each stage independent
and testable.

``` text
Raw text
   |
   v
Input cleanup (non-destructive)
   |
   v
Language and script detection
   |
   v
Story-level analysis
   |
   v
Character / scene / emotional context
   |
   v
Logical segmentation
   |
   v
Per-segment narration planning
   |
   v
Voice and language routing
   |
   v
Local TTS generation
   |
   v
Audio post-processing
   |
   v
Playback queue
```

## 5.1 Input handling

Input may come from:

-   Paste box in the web UI.
-   Chrome selected text.
-   Later: supported reader or PDF text extraction.

Preserve the original source text. Keep any normalized synthesis text as
a separate field. Do not silently alter names, wording, punctuation, or
meaning.

Track source offsets when possible so the player can identify which
source segment is currently playing.

## 5.2 Language detection

The requirement is automatic voice selection with no permanent language
restriction, while the initial supported languages are Bengali and
English.

Design language detection at multiple levels:

-   Document-level language estimate.
-   Paragraph-level language estimate.
-   Sentence- or phrase-level detection when code-switching occurs.
-   Script detection as a useful signal, not the only signal.
-   Confidence score and an `undetermined` state.

A whole document may contain Bengali, English, and mixed
Bengali-English. Do not assume one language for the entire document.

When the language is unsupported or confidence is low:

-   Do not silently use an unrelated voice.
-   Ask the user to choose a supported voice or use a clearly identified
    fallback.
-   Keep the original text unchanged.

## 5.3 Story-level analysis

The LLM should analyze the full available story or a context-preserving
representation of it.

Expected information:

-   Overall premise and atmosphere.
-   Narrative perspective.
-   Characters and relationships.
-   Character traits relevant to delivery.
-   Current scene and setting.
-   Dialogue speakers where inferable.
-   Emotional progression.
-   Tension and conflict.
-   Sarcasm, irony, subtext, and contradictions.
-   Important events that affect later interpretation.

For long stories, do not send unlimited text in a single prompt. Use
hierarchical analysis:

1.  Split the story into context-aware sections.
2.  Analyze each section.
3.  Maintain a compact story summary and character-state memory.
4.  Update the global context as each section is analyzed.
5.  Use relevant context when creating later narration plans.

The context manager must distinguish confirmed information from
uncertain inference.

## 5.4 Emotion and subtext analysis

The model should identify both literal meaning and likely intended
delivery.

Example:

Source:

> "I'm perfectly fine," she said, forcing a smile.

Possible interpretation:

-   Literal meaning: The character claims to be fine.
-   Contextual implication: The character may be hiding sadness.
-   Emotion: restrained sadness or emotional concealment.
-   Delivery: subdued, controlled, not melodramatic.
-   Emphasis: phrase "perfectly fine" may be subtly emphasized.
-   Confidence: model-estimated, not an objective fact.

Do not overinterpret every sentence. Emotion analysis should allow
neutral delivery and uncertainty.

## 5.5 Segmentation

Split text into logical narration units, not arbitrary character counts.

Prefer:

-   Dialogue turns.
-   Sentences.
-   Short groups of related sentences.
-   Paragraphs when they form a coherent delivery unit.

Each segment should preserve its exact original text and source order.

Avoid chunks so small that every sentence sounds disconnected. Avoid
chunks so large that generation latency and memory use become excessive.

## 5.6 Narration plan

Generate structured JSON, validate it with Pydantic, and store it
separately from source text.

Illustrative schema:

``` json
{
  "segment_id": "seg_0001",
  "source_text": "\"I'm perfectly fine,\" she said, forcing a smile.",
  "language": "en",
  "language_confidence": 0.98,
  "speaker": "character_01",
  "emotion": "restrained_sadness",
  "subtext": "The character may be concealing distress.",
  "delivery": "soft_and_controlled",
  "pace": "slow",
  "intensity": 0.55,
  "emphasis": ["perfectly fine"],
  "pause_before_ms": 200,
  "pause_after_ms": 500,
  "confidence": 0.82,
  "supported_controls": []
}
```

This is an internal target format, not a promise that every TTS model
supports all these controls.

The TTS adapter must map the abstract narration plan to real model
capabilities:

-   Supported controls: pass through.
-   Approximate controls: use documented approximations.
-   Unsupported controls: ignore safely and report the limitation in
    diagnostics.

Never invent pitch, emotion, or intensity controls for a model that does
not implement them.

## 5.7 Context continuity

Maintain:

-   Story-level summary.
-   Character profiles.
-   Character emotional state, with uncertainty.
-   Scene state.
-   Recent segment summaries.
-   Current narrative tone.
-   Previous narration decisions.

The next segment should be interpreted in light of earlier segments.
Emotional delivery should evolve naturally rather than reset at every
paragraph.

## 5.8 TTS and voice routing

Do not assume one TTS model is best for every language.

Create a model registry and voice router.

The router should consider:

-   Detected language.
-   Script and code-switching.
-   Model language support.
-   Voice quality benchmark results.
-   Model memory requirements.
-   Available hardware.
-   Supported expressive controls.
-   User voice preference.

Candidate models to evaluate, not pre-approved final dependencies:

-   Orus TTS Mini: candidate to test for Bangladeshi Bengali and English
    claims.
-   F5-TTS Bengali: candidate for Bengali synthesis and reference-voice
    experiments.
-   Kokoro: candidate for English narration; do not assume Bengali
    support.
-   MMS-TTS Bengali: possible Bengali baseline.
-   Tiny-Swara: possible compact Bengali/code-mixed candidate.

Before adoption, verify:

1.  Current model card and repository.
2.  Language and dialect support.
3.  Quality on real Bengali and English samples.
4.  Code-switching behavior.
5.  Actual emotional control capability.
6.  Inference speed and VRAM/RAM requirements.
7.  License for local use, redistribution, and commercial use if
    relevant.
8.  Whether model weights may be bundled or must be downloaded
    separately.

Do not select a model based only on marketing claims or model size.

## 5.9 Audio generation and post-processing

Generate audio segment by segment.

Responsibilities:

-   Queue TTS jobs.
-   Avoid duplicate generation.
-   Cache generated segments when safe and useful.
-   Convert to a consistent playback format.
-   Normalize volume carefully.
-   Insert planned pauses.
-   Preserve order.
-   Report segment generation failures.
-   Allow cancellation.
-   Release memory and temporary files.

Use FFmpeg where appropriate. Avoid processing that damages natural
dynamics or makes narration sound overly compressed.

------------------------------------------------------------------------

# 6. Companion API Design

The Companion is a local service controlled by the UI and extension.

Suggested initial endpoints:

  --------------------------------------------------------------------------------------------
  Method                  Endpoint                                     Purpose
  ----------------------- -------------------------------------------- -----------------------
  GET                     `/api/v1/health`                             Check whether Companion
                                                                       is running

  GET                     `/api/v1/capabilities`                       Return installed models
                                                                       and supported languages

  POST                    `/api/v1/jobs`                               Create a narration job

  GET                     `/api/v1/jobs/{job_id}`                      Get job status and
                                                                       progress

  POST                    `/api/v1/jobs/{job_id}/cancel`               Cancel a job

  GET                     `/api/v1/jobs/{job_id}/plan`                 Retrieve narration plan

  GET                     `/api/v1/jobs/{job_id}/segments`             Retrieve segment
                                                                       metadata

  GET                     `/api/v1/jobs/{job_id}/audio/{segment_id}`   Retrieve generated
                                                                       audio

  WS                      `/api/v1/jobs/{job_id}/events`               Receive progress and
                                                                       segment-ready events

  GET                     `/api/v1/settings`                           Read user settings

  PATCH                   `/api/v1/settings`                           Update user settings
  --------------------------------------------------------------------------------------------

Example job creation request:

``` json
{
  "source": "browser_selection",
  "text": "The selected story text goes here.",
  "options": {
    "auto_detect_language": true,
    "initial_languages": ["bn", "en"],
    "narration_style": "contextual_storytelling"
  }
}
```

Example response:

``` json
{
  "job_id": "job_abc123",
  "status": "queued"
}
```

Possible job states:

``` text
queued
analyzing
planning
generating
partially_ready
completed
failed
cancelled
```

Use a stable API version prefix such as `/api/v1`.

## 6.1 Security

Because websites can cause browser requests to local addresses,
localhost must not be treated as automatically safe.

Implement:

-   Bind only to `127.0.0.1`.
-   Random per-installation or per-session authentication token.
-   Exact allowed-origin checks for the extension and Companion UI.
-   Appropriate CORS configuration.
-   Request size limits.
-   Input validation and rate limiting.
-   No arbitrary file path access from API requests.
-   No shell command execution from user-provided text.
-   No direct exposure of Ollama or TTS ports to webpages.
-   Clear token storage and rotation strategy.
-   Authentication on WebSocket connections as well.
-   CSRF/rebinding protections appropriate to the chosen browser and API
    design.

For Chrome, configure the extension's `host_permissions` for the local
Companion origin. Validate extension origin and authentication on the
Companion. Test actual Chrome behavior; do not assume a permissive CORS
configuration is sufficient.

------------------------------------------------------------------------

# 7. Web MVP

Build this before the Chrome extension.

## 7.1 Main screen

The web UI should include:

-   Large text input area.
-   Paste story action.
-   Analyze button.
-   Language detection result.
-   Story analysis summary.
-   Narration plan preview.
-   Voice/model selection.
-   Generate and play action.
-   Audio player.
-   Segment list and status.
-   Error and model-readiness messages.

## 7.2 MVP workflow

``` text
Open local StoryVoice UI
        |
        v
Paste story
        |
        v
Click Analyze
        |
        v
Companion detects languages
        |
        v
LLM analyzes context and characters
        |
        v
LLM creates narration plan
        |
        v
User inspects plan
        |
        v
Generate audio
        |
        v
TTS creates first segments
        |
        v
Playback begins
        |
        v
Remaining segments generate in background
```

## 7.3 MVP success criteria

-   The UI can communicate with the local Companion.
-   The Companion can communicate with Ollama.
-   Story analysis returns valid structured data.
-   Bengali and English detection work on a defined test set.
-   The selected TTS models produce understandable speech.
-   Mixed-language limitations are visible and documented.
-   Audio can play while later chunks are being generated.
-   A failed segment does not crash the whole application.
-   The user can cancel generation.
-   No paid API or remote inference is used.

------------------------------------------------------------------------

# 8. Chrome Extension Architecture

Use Chrome Manifest V3.

Suggested extension components:

``` text
extension/
├── manifest.json
├── background/
│   └── service-worker.ts
├── content/
│   └── selection.ts
├── popup/
│   ├── popup.html
│   └── popup.tsx
├── player/
│   ├── player.html
│   └── player.tsx
├── services/
│   ├── companion-client.ts
│   ├── audio-client.ts
│   └── messages.ts
└── assets/
```

## 8.1 Selection workflow

1.  User selects text on a webpage.
2.  Context menu displays "Listen with StoryVoice".
3.  User clicks it.
4.  Extension obtains selected text.
5.  Extension checks whether Companion is available.
6.  Extension authenticates with Companion.
7.  Extension submits a narration job.
8.  Extension receives job ID and progress events.
9.  Player displays analysis/generation status.
10. Audio is played as segments become ready.

## 8.2 Player behavior

The player should support:

-   Play and pause.
-   Resume.
-   Stop.
-   Previous and next segment.
-   Seek where audio metadata permits.
-   Playback speed.
-   Current segment display.
-   Generation progress.
-   Voice selection.
-   Error recovery.
-   Close/minimize.

Playback should remain available when the user changes tabs. Choose an
MV3-compatible implementation and test lifecycle behavior carefully. A
service worker is not a permanently running background page; do not rely
on it staying alive indefinitely. Use supported extension audio/document
mechanisms and explicit message/state handling.

## 8.3 Browser limitations

-   Some pages restrict content scripts or text access.
-   Chrome internal pages and certain protected pages cannot be handled
    like ordinary webpages.
-   Selection extraction from PDF viewers may need a separate
    integration or may be unsupported initially.
-   The extension cannot silently install the Companion.
-   Users must install the Windows Companion separately.
-   Extension and Companion versions should have a compatibility check.

------------------------------------------------------------------------

# 9. Windows Companion Installer

The installer is a separate deliverable from the Chrome Web Store
extension.

Responsibilities:

-   Install Companion application files.
-   Create application data directories.
-   Set up Python/runtime dependencies or package the application.
-   Check for required local model runtimes.
-   Detect whether Ollama is installed and running.
-   Help download selected models.
-   Register startup options if the user chooses.
-   Configure local API authentication.
-   Provide a Companion status/tray interface if appropriate.
-   Provide clean shutdown and uninstall behavior.
-   Preserve or remove model files according to explicit user choice.

Do not assume all AI models should be bundled into the installer. Model
files can be large. Prefer a model manager that downloads verified model
files from their official sources after the user chooses them.

Installer and model distribution must respect all third-party licenses.

------------------------------------------------------------------------

# 10. Project Structure

Suggested repository structure:

``` text
StoryVoice/
│
├── README.md
├── PROJECT.md
├── LICENSE
├── .gitignore
│
├── companion/
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── api/
│   │   │   ├── health.py
│   │   │   ├── capabilities.py
│   │   │   ├── jobs.py
│   │   │   ├── narration.py
│   │   │   ├── audio.py
│   │   │   └── settings.py
│   │   ├── intelligence/
│   │   │   ├── story_analyzer.py
│   │   │   ├── emotion_analyzer.py
│   │   │   ├── context_manager.py
│   │   │   ├── segmenter.py
│   │   │   └── narration_planner.py
│   │   ├── speech/
│   │   │   ├── language_detector.py
│   │   │   ├── voice_router.py
│   │   │   ├── model_registry.py
│   │   │   └── adapters/
│   │   ├── audio/
│   │   │   ├── generator.py
│   │   │   ├── processor.py
│   │   │   ├── cache.py
│   │   │   └── playback_queue.py
│   │   ├── database/
│   │   │   ├── db.py
│   │   │   └── models.py
│   │   └── schemas/
│   │       ├── requests.py
│   │       ├── responses.py
│   │       └── narration.py
│   └── tests/
│
├── web-ui/
│   ├── package.json
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── player/
│   │   └── services/
│   └── tests/
│
├── extension/
│   ├── manifest.json
│   ├── src/
│   │   ├── background/
│   │   ├── content/
│   │   ├── popup/
│   │   ├── player/
│   │   └── services/
│   └── assets/
│
├── installer/
│   ├── scripts/
│   └── configuration/
│
├── model-benchmarks/
│   ├── README.md
│   ├── test-corpus/
│   └── results/
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   ├── MODEL_SELECTION.md
│   ├── SECURITY.md
│   └── DEVELOPMENT_STATUS.md
│
└── scripts/
    ├── dev-start.ps1
    ├── dev-stop.ps1
    └── check-environment.ps1
```

This is a target structure. Start with the minimum files required for
Phase 1; do not create empty modules for every future feature
immediately.

------------------------------------------------------------------------

# 11. Development Phases

Work sequentially. Each phase must have a testable deliverable before
moving on.

## Phase 0 --- Hardware and model feasibility

**Goal:** Determine which local models can run acceptably on the target
PC.

Tasks:

-   Record CPU, GPU, VRAM, RAM, free disk space, and Windows version.
-   Check Ollama installation and model availability.
-   Identify candidate LLMs for story analysis.
-   Identify Bengali and English TTS candidates.
-   Review model licenses.
-   Run small inference tests.
-   Benchmark cold start, warm inference, memory use, and generation
    speed.
-   Create a reproducible test corpus.

Deliverables:

-   `docs/MODEL_SELECTION.md`
-   Hardware report.
-   Candidate model benchmark table.
-   Selected initial model configuration.

Exit criteria:

-   At least one local LLM runs successfully.
-   At least one usable Bengali speech path and one usable English
    speech path have been tested, or limitations are documented.
-   Model licensing and distribution constraints are understood.

## Phase 1 --- Companion backend skeleton

**Goal:** Build the local API foundation.

Tasks:

-   Create Python project and virtual environment.
-   Install FastAPI, Uvicorn, Pydantic, and test dependencies.
-   Create health endpoint.
-   Create configuration and logging.
-   Bind to `127.0.0.1`.
-   Add basic authentication design.
-   Connect to Ollama.
-   Add a simple model availability check.
-   Add startup and shutdown scripts for Windows.

Deliverables:

-   Running Companion backend.
-   `/api/v1/health`.
-   `/api/v1/capabilities`.
-   Ollama connectivity test.
-   Basic automated tests.

Exit criteria:

-   Companion starts locally.
-   Health endpoint works.
-   Ollama can be queried from the backend.
-   No external inference request is made.

## Phase 2 --- Story intelligence

**Goal:** Understand a story and generate a reliable narration plan.

Tasks:

-   Define Pydantic schemas.
-   Implement language detection interface.
-   Implement story-level analysis.
-   Implement character and scene extraction.
-   Implement emotional/subtext analysis.
-   Implement logical segmentation.
-   Implement narration-plan generation.
-   Validate LLM JSON output.
-   Add retry/repair logic with strict limits.
-   Preserve original source text.
-   Add context continuity for multi-segment stories.

Deliverables:

-   Story analysis endpoint.
-   Narration plan endpoint.
-   Sample JSON plans for Bengali and English.
-   Test corpus and evaluation notes.

Exit criteria:

-   Valid structured plans are generated.
-   Bengali and English examples are understood sufficiently for the
    MVP.
-   Neutral passages are not forced into exaggerated emotions.
-   Context is maintained across multiple paragraphs.
-   Source text remains unchanged.

## Phase 3 --- TTS model benchmark and adapters

**Goal:** Find practical local voices and connect them through a
replaceable interface.

Tasks:

-   Benchmark candidate Bengali TTS models.
-   Benchmark candidate English TTS models.
-   Test Bengali-English code-switching.
-   Test names, punctuation, dialogue, and long passages.
-   Evaluate voice naturalness and pronunciation.
-   Evaluate expressive controls actually supported.
-   Measure latency and resource use.
-   Implement a common TTS adapter interface.
-   Implement model registry and voice router.
-   Record unsupported controls.

Deliverables:

-   Model benchmark report.
-   At least one working Bengali voice path.
-   At least one working English voice path.
-   Adapter interface and initial adapters.
-   Language-aware routing.

Exit criteria:

-   The system chooses a compatible voice path.
-   Generated audio is intelligible.
-   Unsupported languages/controls are reported honestly.
-   No paid TTS API is required.

## Phase 4 --- Web MVP

**Goal:** Prove the complete paste-to-play experience.

Tasks:

-   Build React + Vite UI.
-   Add story input.
-   Add analyze action.
-   Show detected language and analysis.
-   Show narration plan.
-   Add voice selection.
-   Add generate action.
-   Add audio player.
-   Show segment status.
-   Handle backend disconnection and generation errors.

Deliverables:

-   Local web UI.
-   End-to-end story analysis and speech generation.
-   Usable playback controls.

Exit criteria:

-   A user can paste a Bengali or English story and listen to it.
-   Mixed-language behavior is tested and documented.
-   User can inspect the plan before or during generation.
-   The UI remains responsive during model inference.

## Phase 5 --- Streaming and audio pipeline

**Goal:** Make longer stories practical.

Tasks:

-   Implement background job execution.
-   Implement segment queue.
-   Generate initial segments first.
-   Emit job progress and segment-ready events.
-   Add WebSocket or another suitable event channel.
-   Add audio cache.
-   Add cancellation.
-   Add retry for failed segments.
-   Normalize and combine audio carefully.
-   Maintain segment/source offset mapping.
-   Test long-running jobs and memory release.

Deliverables:

-   Incremental playback.
-   Reliable generation queue.
-   Job status and cancellation.
-   Audio cache and cleanup strategy.

Exit criteria:

-   Playback can start before the entire story finishes generating.
-   A failed segment does not terminate the entire job.
-   Long stories do not cause uncontrolled memory growth.

## Phase 6 --- Chrome Extension

**Goal:** Send selected browser text to the Companion and play the
result.

Tasks:

-   Create Manifest V3 extension.
-   Implement context menu.
-   Capture selected text.
-   Implement Companion client.
-   Add authenticated job creation.
-   Add job status handling.
-   Add floating/player UI.
-   Handle tab changes and extension lifecycle.
-   Handle Companion offline state.
-   Test on ordinary websites and supported reader pages.

Deliverables:

-   Loadable unpacked extension.
-   Selection-to-play workflow.
-   Connection status and error handling.

Exit criteria:

-   Selected text can be sent to the local Companion.
-   Audio can be controlled from the extension.
-   Companion offline state is handled gracefully.
-   Browser lifecycle does not silently stop playback.

## Phase 7 --- Windows installer and model manager

**Goal:** Make installation understandable for non-developers.

Tasks:

-   Choose packaging and installer technology.
-   Package Companion.
-   Add dependency checks.
-   Detect Ollama and installed models.
-   Provide model download and verification.
-   Create local configuration and authentication token.
-   Add start/stop controls.
-   Add optional launch-at-login.
-   Add clean uninstall.
-   Test upgrades and version compatibility.

Deliverables:

-   Windows installer.
-   Companion launch interface.
-   Model setup flow.
-   User installation guide.

Exit criteria:

-   A clean Windows machine can install the Companion using documented
    steps.
-   The user can configure models without editing source code.
-   The Companion does not expose its API to the local network.

## Phase 8 --- Release and publishing

**Goal:** Prepare public distribution.

Tasks:

-   Test extension on supported Chrome versions.
-   Review Chrome Web Store policies.
-   Prepare privacy policy and store listing.
-   Document that Companion installation is separate.
-   Sign/package the Windows installer as appropriate.
-   Review all model and dependency licenses.
-   Test update and recovery workflows.
-   Prepare troubleshooting documentation.

Deliverables:

-   Chrome Web Store submission package.
-   Windows Companion release.
-   User documentation.
-   Privacy and model-license disclosures.

Exit criteria:

-   Extension and Companion versions are compatible.
-   Installation and uninstallation are documented.
-   Privacy behavior is transparent.
-   All distributed dependencies comply with their licenses.

------------------------------------------------------------------------

# 12. Testing and Quality Evaluation

Narration quality is the product's most important differentiator. Do not
judge it only by whether audio is generated.

## 12.1 Test corpus

Create a small, manually reviewed corpus containing:

-   Neutral Bengali prose.
-   Emotional Bengali prose.
-   Bengali dialogue.
-   Bengali-English mixed passages.
-   Neutral English prose.
-   Emotional English prose.
-   English dialogue.
-   Sarcasm and irony.
-   Hidden sadness or concealed distress.
-   Anger and conflict.
-   Suspense.
-   Joy and excitement.
-   Long passages with emotional progression.
-   Proper nouns and uncommon words.

Use text that the project is allowed to test and redistribute.

## 12.2 Evaluation dimensions

Rate each model and narration plan on:

  Dimension                   What to evaluate
  --------------------------- ------------------------------------------------------
  Pronunciation               Are words spoken correctly?
  Naturalness                 Does it sound like fluent speech?
  Language handling           Does it handle Bengali, English, and mixed text?
  Context understanding       Does the plan reflect the story?
  Emotional appropriateness   Does the delivery fit the scene?
  Continuity                  Does emotion evolve consistently?
  Dialogue                    Are character lines distinguishable where supported?
  Latency                     How long before first audio?
  Throughput                  Can it generate faster than or near playback speed?
  Resource use                CPU, RAM, VRAM, disk use
  Stability                   Does it survive long stories and failed segments?

Use human listening evaluation. Automated metrics alone cannot establish
expressive quality.

## 12.3 Important distinction

A narration plan can be excellent while the TTS output remains neutral.
If the voice model cannot express the requested delivery, the system
must identify that limitation.

The project should evaluate the complete chain:

``` text
Correct interpretation
        +
Supported narration controls
        +
Good pronunciation
        +
Natural voice quality
        =
Successful expressive narration
```

------------------------------------------------------------------------

# 13. Privacy, Security, and Offline Behavior

-   Story text should remain on the user's computer.
-   No telemetry containing story text by default.
-   No remote inference.
-   No cloud audio storage.
-   No arbitrary file access through the local API.
-   Use authenticated local requests.
-   Restrict local API binding to loopback.
-   Validate browser origin and extension identity.
-   Provide controls for deleting cached audio and reading history.
-   Clearly explain that initial model downloads require internet
    access.
-   After all required models and dependencies are installed, normal
    inference should work offline.
-   Do not claim the entire installer process is offline if it needs to
    download models or dependencies.

------------------------------------------------------------------------

# 14. Performance and Resource Management

The application must be designed around the user's actual hardware, not
assumed specifications.

Before choosing models, record:

-   CPU model and core count.
-   GPU model.
-   Dedicated VRAM.
-   System RAM.
-   Available disk space.
-   Windows version.

Performance strategy:

-   Load models on demand.
-   Avoid keeping multiple large models in GPU memory unless hardware
    permits.
-   Use smaller quantized LLMs where quality is acceptable.
-   Separate story analysis from TTS generation.
-   Queue work rather than running every segment simultaneously.
-   Generate the first playable segment early.
-   Cache reusable audio carefully.
-   Provide a model unload option.
-   Track CPU, RAM, VRAM, and generation latency during benchmarks.

Do not optimize prematurely. First prove quality, then tune performance.

------------------------------------------------------------------------

# 15. Development Workflow and Agent Instructions

This section is specifically for Claude Code or another coding agent.

## 15.1 Work incrementally

-   Start with Phase 0 and Phase 1 only.
-   Do not build the entire application in one pass.
-   Do not create placeholder implementations for future phases unless
    required by the current phase.
-   Complete one testable milestone before starting the next.
-   Explain significant architectural decisions.
-   Prefer small, maintainable modules.

## 15.2 Before editing

1.  Inspect the existing repository.
2.  Read the project documentation.
3.  Check the current phase and status.
4.  Identify existing implementations before creating new ones.
5.  Do not overwrite working code without understanding it.

## 15.3 After each milestone

Update `docs/DEVELOPMENT_STATUS.md` with:

-   Completed.
-   Remaining.
-   Current phase.
-   Files created or modified.
-   Commands run.
-   Tests passed.
-   Tests failed.
-   Bugs found.
-   Bugs solved.
-   Known limitations.
-   Next exact task.

## 15.4 Engineering rules

-   Use type hints in Python.
-   Use Pydantic for API and narration-plan validation.
-   Use TypeScript for frontend and extension code where practical.
-   Keep model-specific code behind adapters.
-   Keep source text separate from normalized synthesis text.
-   Never hardcode machine-specific absolute paths.
-   Store runtime data in an application data directory, not in the
    source repository.
-   Never commit model weights, generated audio, secrets, tokens,
    virtual environments, or `node_modules`.
-   Include useful error messages and structured logs.
-   Add tests for each new module.
-   Pin dependencies once compatibility has been tested.
-   Document model versions and hashes where practical.
-   Check model and dependency licenses before distribution.

## 15.5 Do not do these things

-   Do not use paid APIs.
-   Do not send story text to external services.
-   Do not start with the Chrome extension.
-   Do not choose a TTS model without Bengali and English listening
    tests.
-   Do not assume every TTS engine supports emotion, pitch, or
    speaking-style controls.
-   Do not rewrite or summarize source text as part of narration.
-   Do not process a long story as one enormous unbounded request.
-   Do not expose the local API on the LAN.
-   Do not build the installer before the local MVP is reliable.
-   Do not bundle model weights until license and distribution terms are
    verified.

------------------------------------------------------------------------

# 16. Initial Definition of Done

The first meaningful release candidate is complete when:

-   [ ] Companion backend runs on Windows 11.
-   [ ] Ollama integration works locally.
-   [ ] Story analysis returns validated structured output.
-   [ ] Bengali detection works on the initial test corpus.
-   [ ] English detection works on the initial test corpus.
-   [ ] Mixed-language limitations and routing are documented.
-   [ ] A usable Bengali TTS path is integrated.
-   [ ] A usable English TTS path is integrated.
-   [ ] Narration plans are generated per segment.
-   [ ] The local web UI supports paste → analyze → plan → generate →
    play.
-   [ ] Audio generation is asynchronous.
-   [ ] Playback controls work.
-   [ ] No paid API is used.
-   [ ] No external inference service is used.
-   [ ] Local API security checks pass.
-   [ ] Known model limitations are documented.

The Chrome Extension and public installer are later release milestones,
not prerequisites for proving the core product.

------------------------------------------------------------------------

# 17. Immediate Next Steps

The next implementation session should do only the following:

1.  Inspect the development PC and collect CPU, GPU, VRAM, RAM, Windows
    version, and available disk space.
2.  Check whether Ollama is installed.
3.  Install or verify Ollama.
4.  Select one small local LLM suitable for structured story analysis.
5.  Create the `companion/` Python project.
6.  Implement FastAPI health and capabilities endpoints.
7.  Connect FastAPI to Ollama.
8.  Add a simple test that submits a short Bengali and English story and
    receives a response.
9.  Record results in `docs/DEVELOPMENT_STATUS.md`.

Do not start TTS integration until the backend foundation is working. Do
not start the extension until the web MVP has demonstrated that the
narration pipeline is worth integrating.

------------------------------------------------------------------------

# 18. Final Product Definition

StoryVoice is a Windows-first, local-first AI narration system with
three components:

-   **StoryVoice AI** understands stories and creates context-aware
    narration plans.
-   **StoryVoice Companion** runs the AI and speech engines locally and
    exposes a secured loopback API.
-   **StoryVoice Extension** captures selected text from Chrome and
    provides a convenient listening experience.

The initial supported languages are Bengali and English, with automatic
language detection and mixed-language handling as a design goal.
Additional languages can be added by registering compatible language
detection and TTS adapters.

The central product requirement is not merely to produce speech. It is
to make the spoken delivery reflect the meaning and emotional context of
the original writing, within the real capabilities of the selected local
voice models.

**Build the intelligence first. Prove the voice quality second. Build
the browser experience third. Package and publish last.**
