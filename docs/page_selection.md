**English** · [فارسی](fa/page_selection.md)

# Whole-document passage selection and normalized scoring

Development results only. The 102 held-out contracts were not used, and the [Stage 6 results](modalities.md) are unchanged.

## Passage selection

The `guided_fields` variant reads every page and fills the same 6,000-character budget in shares: the opening for title, parties and date, then the best-scoring passages for governing law, then for renewal notice. Scores come from weighted phrase rules in `page_selection.py`. Overlapping passages are merged and keep their page numbers.

`measure_page_selection.py` checks whether a labeled evidence span is in the text sent to the model. The 408 development contracts are divided into two fixed halves. Rates below are for the "check" half; [full report](../evaluation/page_selection_dev.json).

| Context | Title | Parties | Date | Governing law | Renewal notice |
| --- | ---: | ---: | ---: | ---: | ---: |
| First 3,000 characters (Stage 6 budget) | 99.5% | 99.0% | 86.0% | 0.6% | 9.8% |
| First 6,000 characters | 99.5% | 99.0% | 88.7% | 4.5% | 25.5% |
| Earlier ranked variant | 100% | 99.5% | 91.9% | 77.0% | 52.9% |
| Per-field selection | 99.5% | 99.5% | 88.7% | 99.4% | 84.3% |

CUAD text has no page breaks, so this check cuts it into page-sized pieces.

## Normalized scoring

`scoring.py` applies the same rules to predictions and references: it ignores case and punctuation, removes role text such as ("Company"), drops label entries that only restate other parties, and ignores "State of" and a trailing US country name in governing law. Labels with only a redacted placeholder are excluded. A wrong value still counts as both a false positive and a false negative.

The country rule was added after reading errors from the run below. It applies equally to all variants. Without it, normalized F1 was 58.1%, 62.8% and 66.2% in table order.

## Model comparison

Qwen2.5-1.5B-Instruct Q4_K_M on 40 native-text PDFs drawn from the check half. [Full report](../evaluation/context_comparison_dev.json).

| Context | Earlier exact F1 | Normalized F1 | Governing law F1 | Malformed |
| --- | ---: | ---: | ---: | ---: |
| First 6,000 characters | 45.9% | 58.8% | 23.2% | 0/40 |
| Earlier ranked variant | 48.3% | 66.2% | 63.8% | 3/40 |
| Per-field selection | 50.9% | 71.8% | 73.5% | 3/40 |

The 95% bootstrap interval for the normalized F1 gain over the first 6,000 characters is 6.4 to 18.9 points, and 1.4 to 10.8 points over the ranked variant.

## Limits

- Renewal notice stays at zero: all four labeled periods in the sample were missed. [Text rules](renewal_notice.md) now handle this field. The label appears in few contracts, so this sample says little about that field.
- Title F1 fell from 80.0% to 72.7%, including the three malformed responses.
- Forty contracts are a small sample, and these numbers must not be compared directly with the Stage 6 held-out table, which used another model, input and scoring rule.
- Some CUAD labels contain typing errors, which count against correct answers.

## Reproduce

Prepare CUAD and start the Qwen server as described in the [local model guide](llm_baseline.md), then run:

~~~bash
.venv/bin/python scripts/measure_page_selection.py
.venv/bin/python scripts/compare_contexts.py --contracts 40 --model "Qwen2.5-1.5B-Instruct Q4_K_M" --variants guided_prompt guided_ranked guided_fields
~~~
