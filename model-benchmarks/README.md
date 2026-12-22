# Model benchmarks (Phase 0)

- `test-corpus/corpus.json`: original passages, free to redistribute.
- `llm_benchmark.py MODEL ...`: structured story analysis through local Ollama.
- `tts_benchmark.py ENGINE`: `tiny-swara`, `piper-bn`, `mms-ben` or `kokoro`, on CPU.
- `results/*.json`: measurements. `results/audio/`: generated speech, not committed.

Model files go in `.models/` at the repository root (not committed). Setup:

```powershell
uv venv -p 3.12 model-benchmarks\.venv
$env:VIRTUAL_ENV = "$PWD\model-benchmarks\.venv"
uv pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cu126   # or .../whl/cpu without an NVIDIA GPU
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

`svara_test.py` also needs the model in Ollama and the SNAC decoder:

- `svara-tts-v1.Q4_K_M.gguf` from `mradermacher/svara-tts-v1-GGUF`, registered with a Modelfile
  holding `FROM <file>`, `TEMPLATE {{ .Prompt }}` and `PARAMETER stop <custom_token_2>`:
  `ollama create storyvoice-svara -f Modelfile`.
- `config.json` and `pytorch_model.bin` from `hubertsiuzdak/snac_24khz` in `.models/expressive/snac/`.
