**English** · [فارسی](fa/modalities.md)

# Paired first-page modality benchmark

The benchmark uses the same SmolVLM-500M-Instruct Q8_0 weights and schema-constrained prompt with three input paths. The model and vision projector run on the two-core Codespace using llama.cpp b13368, with no paid inference API. This controls for model identity while measuring the practical behavior of each input pipeline. It is a small-model, first-page benchmark, not a full-document extraction result.

| Route | Input on physical PDF page 1 |
| --- | --- |
| native | Poppler text, collapsed whitespace and capped at 3,000 characters |
| OCR | Tesseract English text from a 300 DPI rendering, same text preprocessing |
| vision | PNG of the same page, capped at 896 pixels on the longer edge, no text input |

The grammar uses the five project field names. Decode settings are temperature 0, seed 42, and a 144-token output cap. Routes run sequentially within each contract on a two-thread runtime. The per-route input plus inference wall time times two vCPUs is a core-hour proxy only. It excludes downloads, model loading, other workspace activity, and billing rounding. The reports record prompt and completion tokens where the local runtime exposes them, and paid API cost is zero.

Development uses the three Stage 3 CUAD contracts. Before held-out prediction, the freeze step records the runner, split, weight and runtime hashes. Held-out prediction requires that freeze, does not read the labels, and stores an atomic checkpoint per completed contract. A rerun resumes the same configuration. Scoring requires all 102 held-out contracts to have all three predictions. Keep the frozen settings unchanged after reviewing held-out outcomes.

## Scoring and limits

The gold values are contract-level CUAD annotations. A first-page crop can omit the answer, particularly governing law or renewal notice. Those misses still count against recall. Schema-invalid values cannot receive exact-match credit. For a known non-null gold value, a wrong non-null prediction adds both a false positive and a false negative; null adds a false negative. Unsupported gold annotations are excluded. Both-null matches count toward accuracy, but not precision or recall. Malformed whole responses add no exact matches and miss all expected positive fields. Precision and other ratios with no denominator are null.

All three methods use the same OCR witness view from page 1 for the evidence check. The unverified-claim rate is the fraction of non-null outputs the conservative heuristic did not verify; it is not a human-adjudicated hallucination rate. An OCR error, omitted crop, or conservative rule can reject valid evidence, and a located quote can still support an incomplete value. Inference time is for this hardware and this run. Neither a large paid model nor a separate GPU is needed for reproduction.

## Reproduce

Prepare the project and CUAD references using the preceding stage guides. Install Poppler and English Tesseract. Use the same llama.cpp b13368 CPU archive as in the [Stage 4 setup](llm_baseline.md). The development report records the exact SmolVLM revision and hashes. Download the two GGUF files into artifacts/vision, create the revision file, then start the server:

~~~bash
mkdir -p artifacts/vision
REV=$(.venv/bin/python -c 'import json; print(json.load(open("evaluation/modalities_dev.json"))["config"]["model_revision"])')
printf '%s\n' "$REV" > artifacts/vision/revision
for f in SmolVLM-500M-Instruct-Q8_0.gguf mmproj-SmolVLM-500M-Instruct-Q8_0.gguf; do
  curl -fsSL "https://huggingface.co/ggml-org/SmolVLM-500M-Instruct-GGUF/resolve/$REV/$f" -o "artifacts/vision/$f" || exit 1
done
artifacts/llm/llama/llama-b13368/llama-server -m artifacts/vision/SmolVLM-500M-Instruct-Q8_0.gguf --mmproj artifacts/vision/mmproj-SmolVLM-500M-Instruct-Q8_0.gguf -ngl 0 -t 2 -c 4096 -np 1 --host 127.0.0.1 --port 8082
~~~

In another shell:

~~~bash
.venv/bin/python scripts/benchmark_modalities.py predict --split development
.venv/bin/python scripts/benchmark_modalities.py score --split development --report artifacts/vision/dev-metrics.json
.venv/bin/python scripts/benchmark_modalities.py freeze --report artifacts/vision/dev-metrics.json
.venv/bin/python -u scripts/benchmark_modalities.py predict --split test
.venv/bin/python scripts/benchmark_modalities.py score --split test --report artifacts/vision/test-metrics.json
~~~

Input PDFs, model files and raw outputs stay in ignored directories. The model source and license are available on the [SmolVLM model card](https://huggingface.co/ggml-org/SmolVLM-500M-Instruct-GGUF).

The repository workflow uses 12 standard Ubuntu shards with per-job timeouts, then scores the combined set. Its invocation is restricted to the Stage 6 branch and the explicit [run-stage6] marker in the head commit message. Predictions are transferred as private one-day Actions artifacts; only aggregate metrics are committed. The initial compact development configuration reached the output cap, so it was discarded before freezing.

## Observed held-out result

The [successful workflow](https://github.com/blackswift7/document-intelligence-pipeline/actions/runs/51683768908) processed 102 paired held-out contracts. Estimated rounded standard-runner usage was 75 minutes across 13 jobs, using job start and completion timestamps. Refer to GitHub billing for authoritative usage.

| Route | Precision | Recall | F1 | Exact field accuracy | Unverified claims | Total input + inference seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| native | 16.56% | 20.83% | 18.45% | 15.97% | 401/490 | 1036.3 |
| ocr | 13.87% | 17.19% | 15.35% | 13.17% | 408/485 | 1238.5 |
| vision | 5.66% | 6.51% | 6.05% | 4.99% | 419/450 | 1578.2 |

The [aggregate JSON report](../evaluation/modalities_test.json) includes contract coverage, per-field confusion counts, malformed responses, model token counts, and the frozen configuration.
