# Model benchmarks (Phase 0)

- `test-corpus/corpus.json`: original passages, free to redistribute.
- `llm_benchmark.py MODEL ...`: structured story analysis through local Ollama.
- `tts_benchmark.py ENGINE`: `tiny-swara`, `piper-bn`, `mms-ben` or `kokoro`, on CPU.
- `results/*.json`: measurements. `results/audio/`: generated speech, not committed.

Model files go in `.models/` at the repository root (not committed). Setup:

```powershell
uv venv -p 3.12 model-benchmarks\.venv
$env:VIRTUAL_ENV = "$PWD\model-benchmarks\.venv"
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
uv pip install -r model-benchmarks\requirements.txt
```

| Engine | Files to place in `.models/` |
| --- | --- |
| tiny-swara | `tiny-swara/`: the Hugging Face repo `Xeven7/tiny-swara`; also eSpeak NG 1.52 extracted under `espeak/` |
| piper-bn | `piper/bn_BD-google-medium.onnx` and `.onnx.json` from `rhasspy/piper-voices` |
| mms-ben | downloaded automatically from `facebook/mms-tts-ben` |
| kokoro | `kokoro/kokoro-v1.0.onnx` and `voices-v1.0.bin` from the kokoro-onnx `model-files-v1.0` release |

eSpeak NG can be unpacked without installing it:
`msiexec /a espeak-ng.msi /qn TARGETDIR=<full path to .models\espeak\root>`
