**English** · [فارسی](fa/model_choice.md)

# Larger model and shorter answers

Two changes were tested together: Qwen2.5-7B-Instruct in place of the 1.5B model, and two rewritten prompt lines. Page selection, text rules and scoring stayed the same. [Full report](../evaluation/model_prompt_dev.json).

## What changed in the prompt

With the old prompt, the 7B model found parties better but lost points on other fields by copying too much, such as "the internal laws of the State of Delaware" for Delaware, or "EXHIBIT A" before a title. The new prompt asks for the title only and the place name only. It is `STRUCTURED_PROMPT` in `llm_extraction.py`.

## Method

1. **Tuning:** both models and both prompts on 100 contracts from the tuning half. The new prompt was written after reading errors on these contracts.
2. **Confirmation:** 160 contracts from the other development half, which earlier model comparisons had not used. This step was allowed only if the 7B model with the new prompt clearly beat the current pipeline in step 1. The rule was written before the results were seen.

One of the 160 contracts was run once while testing the experiment code. The prompt was not changed afterwards. The notice rules had earlier been measured on this half, but not tuned on it.

## Results on the 160 confirmation contracts

| Setup | Precision | Recall | F1 | Wrong answers | Median time |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.5B, old prompt | 79.9% | 77.4% | 78.6% | 125 | 1.0 s |
| 1.5B, new prompt | 82.1% | 78.8% | 80.4% | 110 | 1.0 s |
| **7B, new prompt** | 86.1% | 82.2% | **84.1%** | 85 | 4.1 s |

The 95% bootstrap interval for the F1 gain of the last row is 3.0 to 8.1 points over the first row, and 1.5 to 6.1 points over the second. Times are from a free Google Colab GPU. No response was malformed.

| Field | 1.5B, old prompt F1 | 7B, new prompt F1 |
| --- | ---: | ---: |
| Document name | 80.6% | 91.9% |
| Parties | 63.9% | 70.6% |
| Agreement date | 84.2% | 85.4% |
| Governing law | 87.7% | 91.0% |
| Renewal notice (text rules, no model) | 77.8% | 77.8% |

## Results on the 100 tuning contracts

| Setup | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| 1.5B, old prompt | 79.7% | 77.4% | 78.6% |
| 1.5B, new prompt | 80.9% | 78.0% | 79.4% |
| 7B, old prompt | 80.6% | 76.4% | 78.4% |
| 7B, new prompt | 85.0% | 80.6% | 82.7% |

The larger model alone did not improve the total. It needed the new prompt.

## Limits

- Under the stricter exact rule, where "State of Nevada, USA" does not match the label "Nevada", the 7B model is not better: 62.9% F1, against 65.5% for the 1.5B model with the old prompt and 70.4% with the new one. Most of the difference is in governing law.
- Parties remain the weakest field. Some of its errors come from the labels, such as a misspelled company name.
- The date gain is not proven. The 7B model gives fewer wrong dates but leaves more empty.
- The 7B model is about four times slower on a GPU, and took more than 30 seconds per contract on a four-core CPU.
- These are development results. On the 102 held-out contracts, the 7B version later reached 78.3% F1 and the 1.5B version 72.6%. See the [final test](results.md).

## Reproduce

Prepare CUAD and the 7B server with the [local model guide](llm_baseline.md), then run:

~~~bash
.venv/bin/python scripts/compare_contexts.py --part check --skip 40 --contracts 160 --variants combined --model "Qwen2.5-7B-Instruct Q4_K_M" --weights artifacts/llm/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf
~~~
