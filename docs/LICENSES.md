# Licences

Audited 2026-12-23 for 0.1.0. Re-check when a model or a dependency changes. The full texts and
attributions shipped to users are in [`THIRD_PARTY_NOTICES.txt`](../THIRD_PARTY_NOTICES.txt), which
`packaging/make-notices.py` rebuilds with every installer.

GolpoVerse's own code is **MIT** ([`LICENSE`](../LICENSE), copyright 2026 Omor Faruq).

## The voice and its lineage (downloaded by setup, not redistributed by us)

| Layer | Licence as published | Where checked |
|---|---|---|
| Llama 3.2 3B Instruct (Meta) | Llama 3.2 Community License | Hugging Face model API |
| Orpheus 3B pretrained and `3b-hi-ft-research_release` (Canopy Labs) | Apache-2.0 | Hugging Face model API (files are gated; only the metadata was read) |
| Svara-TTS v1 (Kenpath) | Apache-2.0 | Model card; confirmed by the owner |
| GGUF conversion (mradermacher) | Apache-2.0 | Model card |
| SNAC 24 kHz decoder | MIT | Model card and the repository's LICENSE |

Canopy labels its models Apache-2.0 although they are fine-tuned from Llama 3.2. We do not assume that
label replaces Meta's terms. We treat both as applying:

- "Built with Llama" is shown on the extension's options page, in the README and in the notices.
- The notices include the Llama 3.2 licence, its Acceptable Use Policy and Meta's attribution line.
- If GolpoVerse ever **redistributes** the voice or a model trained from it, the Llama licence also
  requires the model's name to begin with "Llama" and a copy of the licence to travel with it. Keep
  downloading from Hugging Face instead.
- The policy's EU restriction is about Llama 3.2's multimodal models. This voice is text-only.
- The speech datasets behind Svara (SYSPIN, SPICOR, RASA, IndicTTS) are credited. Their licences were not
  audited; we do not distribute them.

This is an engineering reading of the licences, not legal advice.

## Other downloads

| Item | Licence |
|---|---|
| Ollama | MIT |
| qwen3.5:4b | Apache-2.0 (`ollama show`) |

## In the installer

| Component | Licence |
|---|---|
| Python 3.12 and its libraries | PSF-2.0 and others |
| Python packages (`companion/requirements.txt`) | MIT, BSD, Apache-2.0, PSF-2.0; `certifi` is MPL-2.0, unchanged |
| numpy (with OpenBLAS) | BSD and bundled licences |
| onnxruntime-directml | MIT |
| `DirectML.dll`, Visual C++ runtime | Microsoft redistributable terms (not open source) |
| React, react-dom, scheduler | MIT |
| PyInstaller bootloader | GPL-2.0-or-later with an exception that lets the packaged program use any licence |
| Inno Setup | Free, including for commercial use, under the Inno Setup licence |

## Must not ship

MMS-TTS (non-commercial only). The other engines in `docs/MODEL_SELECTION.md` are not used.
