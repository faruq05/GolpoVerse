# Model selection (Phase 0)

Measured 2026-12-22 on the PC in [HARDWARE_REPORT.md](HARDWARE_REPORT.md). Raw numbers are in
`model-benchmarks/results/`.

## Initial configuration

| Role | Choice | Status |
| --- | --- | --- |
| Story analysis LLM | `qwen3.5:4b` (Apache-2.0) | Selected |
| Bengali speech | tiny-swara: female `BF`, male `BM` | Selected; owner approved the female voice by ear |
| English speech | Kokoro-82M: female `af_heart`, male `am_michael` | Selected; owner approved the female voice by ear |

No speech engine is integrated into the Companion yet. That is Phase 3.

## LLM results

12 passages, structured JSON output, temperature 0, 4096-token context.

| Model | Valid JSON | Language right | Warm reply | Tokens/s | Model load (cold) | License |
| --- | --- | --- | --- | --- | --- | --- |
| qwen3.5:4b (3.3 GB) | 12/12 | 11/12 | 1.8 s | 54 | 13 s | Apache-2.0 |
| gemma4:e2b (4.6 GB) | 12/12 | 11/12 | 1.1 s | 64 | 20 s | Apache-2.0 |
| llama3.2:3b (2.0 GB) | 12/12 | 9/12 | 1.4 s | 84 | 58 s | Llama 3.2 Community |

- The very first load of a freshly downloaded model took 255 to 260 s for both new models
  (first load of llama3.2:3b in this run: 58 s). Later loads of the new models took 13 to 20 s.
  The cause was not investigated; disk reads and antivirus scanning are guesses.
- Ollama reported 3.14 GB in VRAM for qwen3.5:4b. For gemma4:e2b it reported 0.32 GB, which
  does not look right: `nvidia-smi` showed about 3.9 GB in use in total while it was loaded.
- The JSON files also hold an `emotion_match` keyword count (qwen 5, llama 3, gemma 2 of 12).
  It is too crude to rank models: "melancholic" does not match "sadness". The choice rests on
  reading the outputs.

### Reading the outputs

- **qwen3.5:4b** gave the most specific and usable analyses in both languages, including
  sarcasm. Weak spots: it labelled the hidden-sadness line "tense, forced" rather than sad,
  and labelled the Bengali-English mixed line as Bengali.
- **gemma4:e2b** was correct but terse ("Slowly", "Softly"), and read the hidden-sadness line
  as delivered "calmly".
- **llama3.2:3b** often answered in Bengali, misread Bengali passages and labelled some English
  ones Bengali. Not suitable.

All three missed the mixed-language label, so Phase 2 must detect language with a dedicated
library and script rules, not the LLM.

## Speech results (CPU)

RTF is synthesis time divided by audio length; below 1 is faster than real time.

| Engine | Language | Load | Typical RTF | Memory | License | Distribution notes |
| --- | --- | --- | --- | --- | --- | --- |
| tiny-swara int8 (8 MB) | Bengali, some English | 2 s | 0.06 to 0.2 (first call 0.7) | 85 MB | Apache-2.0 | Trained on AI4Bharat Rasa; follow its terms. Needs eSpeak NG (GPL-3.0, separate program) |
| Piper bn_BD google medium (77 MB) | Bengali | 3 s | 0.11 to 0.3 | 230 MB | Voice data CC BY-SA 4.0 and CMU | `piper-tts` runtime is GPL-3.0-or-later |
| MMS-TTS ben (145 MB) | Bengali | 40 s | 0.8 to 1.4 | 550 MB | CC BY-NC 4.0 | Non-commercial only |
| Kokoro-82M ONNX (325 MB) | English | 5 s | 1.1 to 1.8 | 720 MB | Apache-2.0 (wrapper MIT) | Slower than real time on this CPU |

Memory is the resident-set increase of the benchmark process.

- On 2026-12-22 the owner listened to one line each and accepted tiny-swara `BF` and Kokoro
  `af_heart`. The male voices have not been judged yet, and neither have longer passages or
  code-switching. Samples are in `model-benchmarks/results/audio/`.
- None of the four offers emotion control. tiny-swara exposes speed, pitch shift and pitch
  range; those are the only expressive knobs tested candidates appear to offer beyond speed.
- Kokoro needs a faster path before long stories work: the int8 model or GPU execution are
  the things to try in Phase 3.
- English words inside Bengali text are only approximated by the Bengali voices.

## Expressive speech test: svara-TTS v1 (2026-12-22)

Added after the owner asked for as much emotion and storytelling style as free models allow.

- `kenpath/svara-tts-v1` (Apache-2.0), Q4_K_M GGUF of 2.0 GB in Ollama, decoded with
  `hubertsiuzdak/snac_24khz` (MIT).
- Bengali and Indian English, male and female, with end-of-sentence tags such as
  `<happy>`, `<sad>`, `<anger>` and `<fear>`.
- Runs fully on the GPU (2.6 GB). 8 of 8 lines generated. Synthesis takes about 1.6 to 1.8
  times the audio length, so it is slower than real time (first call about 4 times).
- One sad female Bengali line came out 11.3 s long against 5.9 s for the male voice on the
  same text. Check it by ear for drawn-out or repeated speech.
- **Not yet judged by ear.** If accepted, it replaces tiny-swara and Kokoro as the main voices,
  and they remain the fast fallback.

Indic Parler-TTS was not tested: its download needs a Hugging Face login and accepting access
terms. Orpheus Bangla (`asif00`) was not tested: its card calls it a proof of concept trained on
955 clips and not for production.

## Speed (Phase 3)

Where the time went for svara, per second of audio:

| Step | Before | After |
| --- | --- | --- |
| Speech tokens (Ollama, GPU, 63 to 69 tokens/s; 82 needed for real time) | about 1.25 s | unchanged |
| Audio decoding | 0.4 to 0.65 s (PyTorch, CPU) | about 0.03 s (ONNX, DirectML) |

Synthesis is now about 1.5 times the audio length on the two sample stories, including pauses
and retries. It is still slower than real time, so playback needs a head start (Phase 5).
Listening time also shrank: silence at clip ends is trimmed and planned pauses are capped at
0.7 s (the Bengali sample went from 48 s to 34 s). Speed 0.6x to 1.8x is applied afterwards
without changing pitch.

tiny-swara and Kokoro are not wired in as backups: they cannot express emotion, and Kokoro is
no faster than svara here (its ONNX model does not run on DirectML).

## Candidates not run

| Candidate | Why |
| --- | --- |
| Orus TTS 1.0 Mini Beta | Its model card says "Private beta for evaluation by Orus Research and invited testers. Not for redistribution." Needs the authors' permission first. |
| Mithi Tiny | Apache-2.0, Bengali and English. Ships a 357 KB `run.py` that has not been reviewed, so it was not executed. |
| F5-TTS Bengali, Indic Parler-TTS, Maya 2 Native | Larger models, not evaluated. Revisit in Phase 3 if the small voices sound poor or if emotion control is required. |

## Pinned versions

| Item | Revision |
| --- | --- |
| Ollama | 0.40.25 |
| qwen3.5:4b | `d8b0f5e9760c` |
| gemma4:e2b | `b37049369adf` |
| Xeven7/tiny-swara | `9432a340c46249c8acae4ff4b062d46b9cbd1991` |
| facebook/mms-tts-ben | `0da99de6074c8829121cdabfbdba423af18e8e56` |
| Piper voice, Kokoro files | latest at download time; hashes not recorded |
