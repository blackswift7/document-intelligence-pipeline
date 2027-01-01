**English** · [فارسی](fa/llm_baseline.md)

# Local LLM extraction baseline

The model is Qwen2.5-1.5B-Instruct, quantized to Q4_K_M GGUF and served by llama.cpp on two CPU threads. Four-bit weights fit this Codespace with room for inference, at a possible quality cost compared with full-precision weights or a larger model. The client connects only to IPv4 loopback on a configurable port. No inference provider receives contract text.

- [Official Qwen model and Apache 2.0 license](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF)
- [Official llama.cpp b13368 release](https://github.com/ggml-org/llama.cpp/releases/tag/b13368)

## Recommended model

Qwen2.5-7B-Instruct gives the best result in the [final test](results.md), F1 78.3% against 72.6% for the 1.5B model. See [how it was chosen](model_choice.md). Its files take 4.7 GB. These commands download it with the CPU runtime and start the server:

~~~bash
mkdir -p artifacts/llm/llama
REV=bb5d59e06d9551d752d08b292a50eb208b07ab1f
for PART in 1 2; do
  FILE="qwen2.5-7b-instruct-q4_k_m-0000$PART-of-00002.gguf"
  curl -fsSL "https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF/resolve/$REV/$FILE" -o "artifacts/llm/$FILE"
done
curl -fsSL https://github.com/ggml-org/llama.cpp/releases/download/b13368/llama-b13368-bin-ubuntu-x64.tar.gz -o artifacts/llm/llama.tar.gz
tar -xzf artifacts/llm/llama.tar.gz -C artifacts/llm/llama
artifacts/llm/llama/llama-b13368/llama-server -m artifacts/llm/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf -c 4096 -np 1 --host 127.0.0.1 --port 8081
~~~

With an NVIDIA GPU, use the two official `ubuntu-cuda` archives of the same release, the runtime and its `cudart` libraries, and add `-ngl 99`. On a computer with little memory or no GPU, the 1.5B model under "Reproduce the run" is the lighter choice. The rest of this page describes the first experiment with that model.

## Experiment design

All variants use the same Stage 3 development PDFs checked by SHA-256, native text extraction across the whole PDF, a 6,000-character excerpt budget, temperature 0, seed 42, and a 240-token output cap. The three variants change one component at a time:

| Variant | Prompt | Context |
| --- | --- | --- |
| baseline | Basic output fields and types | Initial page-tagged text |
| guided_prompt | Field definitions and instructions for ambiguous cases | Initial page-tagged text |
| guided_ranked | Same guided prompt | Whitespace-normalized overlapping chunks ranked by contract cues |

Ranking retains the first chunk, then prioritizes explicit party, governing-law and renewal-notice clues. It restores source order and keeps original page numbers. This policy is deterministic and cheap. It can miss unusual wording and clauses split across chunks; the excerpt cap can hide evidence. Source evidence and semantic validation are later work. JSON object mode and basic shape checks are used identically for all three variants.

The development score is exact value agreement with the CUAD reference after case and whitespace normalization. Party order is ignored and a trailing quoted role is stripped when recognizable. An exact match on a null reference is counted; present-only matches and predicted positives are reported separately. Unsupported reference labels are excluded, and an invalid response counts as an error on every eligible field. This smoke run has three contracts, so neither the scores nor the timing establish which method generalizes. In particular its timing can include warm-up and prompt-cache effects. The held-out split is unused.

## Reproduce the run

Use the Ubuntu Codespace and the Python environment in the project README. Generate CUAD references and download the three smoke PDFs first using the commands in [CUAD data and evaluation design](cuad.md) and [PDF and OCR baseline](pdf_ocr.md). The checked-in report pins the weight revision, weight hash and runtime archive hash.

~~~bash
mkdir -p artifacts/llm/llama
REV=$(.venv/bin/python -c 'import json; print(json.load(open("evaluation/llm_dev_smoke.json"))["model_revision"])')
printf '%s\n' "$REV" > artifacts/llm/model-revision
curl -fsSL "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/$REV/qwen2.5-1.5b-instruct-q4_k_m.gguf" -o artifacts/llm/model.gguf
curl -fsSL https://github.com/ggml-org/llama.cpp/releases/download/b13368/llama-b13368-bin-ubuntu-x64.tar.gz -o artifacts/llm/llama.tar.gz
sha256sum artifacts/llm/model.gguf artifacts/llm/llama.tar.gz
tar -xzf artifacts/llm/llama.tar.gz -C artifacts/llm/llama
artifacts/llm/llama/llama-b13368/llama-server -m artifacts/llm/model.gguf -ngl 0 -t 2 -c 4096 -np 1 --host 127.0.0.1 --port 8081
~~~

When the server is ready, run in another terminal:

~~~bash
.venv/bin/python -m document_intelligence.llm_extraction data/cuad/pdf-smoke/contract-1.pdf --variant guided_ranked
.venv/bin/python scripts/smoke_llm.py
.venv/bin/python -m unittest discover -s tests -v
~~~

Use Ctrl+C in the server terminal when finished. Raw predictions, weights and run logs stay under ignored artifacts/llm/. The [checked-in summary](../evaluation/llm_dev_smoke.json) captures per-field counts, wall time and token usage.

## Observed Codespace run

| Variant | Valid responses | Exact field matches | Exact present-value matches | Inference seconds |
| --- | ---: | ---: | ---: | ---: |
| baseline | 1/3 | 3/15 | 3/13 | 152.33 |
| guided_prompt | 3/3 | 8/15 | 6/13 | 142.86 |
| guided_ranked | 3/3 | 7/15 | 5/13 | 126.99 |

The basic prompt returned incompatible types for the notice period and parties in two different responses. Parties had zero exact matches across variants under the stated matching rule. The ranked-context variant was faster in this run and lost one exact value match compared with the same prompt on the initial context. Do not select a final configuration from this sample alone.
