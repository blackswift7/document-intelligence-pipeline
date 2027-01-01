**English** · [فارسی](fa/results.md)

# Results and comparison with published work

## What the measures mean

- **Precision:** of the answers the system gave, the share that were right.
- **Recall:** of the answers present in the contracts, the share it found correctly.
- **F1:** one score combining precision and recall. 100% is perfect.
- **Malformed:** a response with the wrong shape, which cannot be used.

## Final test

The pipeline at commit `48db07b` was run once on all 102 held-out contracts. The three versions, the primary measure (normalized F1 of the 7B version) and the scoring were fixed beforehand, and labels were opened only after every answer was saved. Before the run, the PDFs were only checked for readable text and prompt length. [Full report](../evaluation/final_test.json).

| Version | Precision | Recall | F1 | Wrong answers | Malformed |
| --- | ---: | ---: | ---: | ---: | ---: |
| First version, 1.5B model, first 6,000 characters | 58.6% | 58.5% | 58.6% | 158 | 4/102 |
| Current version, 1.5B model | 72.9% | 72.3% | 72.6% | 103 | 0/102 |
| Current version, 7B model | 80.3% | 76.5% | **78.3%** | 72 | 0/102 |

The 95% bootstrap interval for the final F1 is 74.0% to 82.4%. The 7B version gains 15.9 to 23.6 points over the first version and 2.3 to 9.1 points over the current 1.5B version.

| Field | First version F1 | Current, 7B F1 |
| --- | ---: | ---: |
| Document name | 77.0% | 83.2% |
| Parties | 56.0% | 62.7% |
| Agreement date | 81.1% | 83.1% |
| Governing law | 22.7% | 89.6% |
| Renewal notice (13 labels) | 0% | 64.0% |

The result is lower than the 84.1% on development contracts, mostly in document names and parties. Under the stricter exact rule, F1 is 49.8%, 63.3% and 58.1% in the order of the first table, so the 7B model is not better than the 1.5B model there. No rule or prompt was changed after the test. These contracts can no longer serve as unseen data for later versions.

CUAD contains a few related contracts in both parts. Comparing eight-word sequences, one of the 102 held-out contracts shares 90% of its text with a development contract, and two more share over half. No rule or prompt was tuned on the closest match, and three contracts can move the result only slightly.

## Extraction and the evidence audit

All scores on this page measure the extracted answers. The demo then applies a [stricter audit](evidence_validation.md) that accepts a value only with a matching source quote. On the 40 development contracts below, with the 1.5B model, accepted values had 86.0% precision and 55.6% recall, against 74.6% and 73.6% before the audit. So the demo shows fewer wrong values, and leaves more correct ones for a person to confirm.

## Development result for the larger model

| On 160 development contracts | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| Previous version, 1.5B model | 79.9% | 77.4% | 78.6% |
| Current version, 7B model and new prompt | 86.1% | 82.2% | **84.1%** |

The 95% interval for the gain is 3.0 to 8.1 points. [Method, fields and limits](model_choice.md).

## Earlier progress with the 1.5B model

These are 40 other contracts, so do not compare the numbers directly with the table above.

Qwen2.5-1.5B-Instruct Q4_K_M on the same 40 development contracts, from the half not used to tune the rules. Two small exceptions: a country-name scoring rule and four renewal clauses were looked at in this sample earlier, as noted in the linked pages. Normalized scoring; [full report](../evaluation/supported_answers_dev.json).

| Step | Precision | Recall | F1 | Malformed |
| --- | ---: | ---: | ---: | ---: |
| First 6,000 characters | 57.2% | 60.4% | 58.8% | 0/40 |
| Earlier ranked passages | 65.8% | 66.7% | 66.2% | 3/40 |
| Passages chosen per field | 72.0% | 71.5% | 71.8% | 3/40 |
| + notice rules and fixed output shape | 68.6% | 74.3% | 71.3% | 0/40 |
| + unsupported answers withheld | 74.6% | 73.6% | **74.1%** | 0/40 |

Under the stricter exact rule, the first and last rows are 45.9% and 53.1%. The 95% bootstrap interval for the F1 gain is 8.4 to 21.6 points from the first row to the last, and 0.9 to 4.4 points for the last step alone.

| Field | First row F1 | Last row F1 |
| --- | ---: | ---: |
| Document name | 80.0% | 73.4% |
| Parties | 60.0% | 62.5% |
| Agreement date | 73.0% | 86.2% |
| Governing law | 23.2% | 79.4% |
| Renewal notice (4 labels in the sample) | 0% | 66.7% |

## Withholding unsupported answers

`support.py` keeps a title or party only if the name occurs in the contract, a date only if that date is written there, and a governing law only if the place appears beside the word "law". Otherwise the field is left empty and the answer is listed as withheld. Dates with a named month are rewritten as YYYY-MM-DD.

It reduced wrong answers from 49 to 36 and lost one correct date. On 40 tuning contracts F1 rose from 74.8% to 79.1%. It shows that wording is present, not that the answer is right, and it can withhold a correct answer phrased unusually, such as "English law".

## Published results

| Work | Task | Result |
| --- | --- | --- |
| This project | 5 CUAD fields, local 7B model, 102 test contracts | F1 0.78 |
| [Metadata Extraction Leveraging LLMs](https://arxiv.org/abs/2510.19334) | About 8 similar CUAD fields, large hosted models | F1 0.66-0.77 basic, 0.80-0.84 improved |
| [ContractEval](https://arxiv.org/abs/2508.03080) | All 41 CUAD clause types, 102 test contracts | F1 0.64 GPT-4.1 mini, 0.54 Qwen3 8B, 0.19 Gemma 3 4B |
| [CUAD paper](https://arxiv.org/abs/2103.06268) | All 41 clause types, trained models | 47.8% AUPR, a different measure |

These are not like-for-like: fields, contracts, models and matching rules differ. The first published row is the closest task, and our result is just above its basic methods and below its improved ones. ContractEval covers far more and harder clause types, so a higher number here does not mean a better system.

The [Stage 6 held-out result](modalities.md) of 18.45% F1 used another model, only the first page, and the exact rule. Do not compare it directly with the final test above.

## Reproduce

The command for the 160-contract development result is in [Larger model and shorter answers](model_choice.md). For the earlier table, prepare CUAD and the 1.5B server with the [local model guide](llm_baseline.md). Its last two rows used the older prompt, so check out commit `55e40fd` to reproduce them exactly.

~~~bash
.venv/bin/python scripts/compare_contexts.py --contracts 40 --model "Qwen2.5-1.5B-Instruct Q4_K_M"
~~~
