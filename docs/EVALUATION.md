# Phase 2 evaluation notes (2026-12-22)

Model: `qwen3.5:4b`. Plans for two short stories are in [samples/](samples/); the emotion check
over the 12 corpus passages is in `model-benchmarks/results/plan_corpus.json`.

## Results

- Valid plans for every input; no retries or warnings in the two sample stories.
- Language: 12 of 12 corpus passages correct (script rules plus `py3langid`, not the LLM).
- Emotion: 10 of 12 passages had at least one line in the expected family. This is a coarse
  check written for this corpus, and the prompt was adjusted while looking at it, so it
  overstates how well new text will do.
- Neutral passages (library hours, train arrival, proper nouns) stayed neutral.
- Misses: the single-line hidden-sadness passage was read as `tense` (inside the longer English
  story the matching line was `sad`); in the long progression the last line was not placed in
  the expected family.

## Weak spots seen

- Speaker names are often missing: a quote without an English-style tag is given to `narrator`,
  and so are some tagged ones. This decides which voice reads a line.
- `tense` is over-used in the English sample.
- Character gender comes from the model's analysis and can be `unknown`.
- svara sometimes drags: one short English line came out 24.9 s long. `render_plan.py` retries
  with another seed when a take is far too long. The Phase 3 adapter needs the same guard.
- svara has tags only for happy, sad, anger and fear. `tense`, `tender` and `sarcastic` are read
  untagged, and pace, intensity and emphasis are not applied.
