# Licences of what StoryVoice distributes

Checked on 2026-12-23 for the 0.1.0 release. Re-check when a model or a dependency changes.

## Models (downloaded during setup)

| Model | Used for | Licence | Notes |
|---|---|---|---|
| qwen3.5:4b (Ollama) | Story analysis and narration plans | Apache-2.0 (from `ollama show`) | Keep the licence text with any copy you redistribute |
| svara-tts-v1, Q4_K_M GGUF (mradermacher conversion) | Voice | Apache-2.0 (as stated in `scripts/setup-speech.ps1`, not yet checked against the model card) | Confirm on the upstream model card before the store listing |
| SNAC 24 kHz decoder (onnx-community/snac_24khz-ONNX) | Turns the voice's tokens into audio | MIT (as stated in `scripts/setup-speech.ps1`, not yet checked against the model card) | |

## Runtime dependencies (`companion/requirements.txt`, pinned)

All permissive: MIT, BSD-3-Clause, Apache-2.0 or PSF-2.0, plus `certifi` (MPL-2.0, unchanged) and
`numpy` (BSD and bundled licences). `onnxruntime-directml` is MIT.

## Packaging tools (not shipped as code)

- **PyInstaller** (used to build the Companion folder) is GPL-2.0-or-later with a bootloader exception
  that allows distributing programs built with it under any licence. The packaged Companion therefore
  does not impose the GPL on StoryVoice.
- **Inno Setup** (builds the installer) is free to use; the installer carries no Inno code beyond its
  runtime.

## Not used by default

- Llama 3.2 (Community licence) and the other speech engines from `docs/MODEL_SELECTION.md`
  (tiny-swara, Piper, MMS-TTS, Kokoro). MMS-TTS is non-commercial only and must not ship.

## Open item

**The project itself has no LICENSE file yet.** Choose a licence for StoryVoice before publishing.
Without one, others have no permission to reuse the code.
