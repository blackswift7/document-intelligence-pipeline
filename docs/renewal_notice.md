**English** · [فارسی](fa/renewal_notice.md)

# Renewal-notice rules and constrained model output

Development results only. The 102 held-out contracts were not used.

## What changed

- `renewal_notice.py` finds the notice period with text rules over the whole document and returns its page and clause. It separates notice from the length of a renewal term and skips insurance clauses. Its answer replaces the model's, even when it finds nothing.
- The model's output is constrained to the five-field JSON shape, with at most 12 parties and a 400-token cap. Repeated party names are dropped.
- The evidence check ignores term lengths, so "one (1) year terms unless ... thirty (30) days" can support 30 days. Two different notice lengths in one sentence are still rejected.

The demo and the `llm_extraction` command use this combined method by default.

## Renewal notice alone

[Full report](../evaluation/renewal_notice_dev.json) on CUAD text. Rules and their threshold were tuned on the first half.

| Contracts | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| Tuning half (205) | 91.2% | 79.5% | 84.9% |
| Check half (199) | 88.6% | 70.5% | 78.5% |

The check half is not perfectly unseen: the clauses of the four labeled contracts in the 40-contract sample below were read before the rules were written.

A one-off test asked the model only for this field, with selected passages, on all 39 tuning contracts with a notice and 39 without. It reached 67.4% F1 against 88.6% for the rules, and often copied the example from its prompt. These figures are higher than for typical contracts because half the set had a notice.

## All five fields

Qwen2.5-1.5B-Instruct Q4_K_M on the same 40 check-half PDFs as the [context comparison](page_selection.md). [Full report](../evaluation/renewal_notice_comparison_dev.json).

| Method | Normalized F1 | Precision | Recall | Field accuracy | Renewal notice found | Malformed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Per-field selection | 71.8% | 72.0% | 71.5% | 70.3% | 0 of 4 | 3/40 |
| Combined | 71.3% | 68.6% | 74.3% | 73.8% | 2 of 4 | 0/40 |

This run predates the [support check](results.md), which the combined method now includes, so rerunning gives the newer figures.

Overall F1 did not improve: the 95% bootstrap interval for the change is -2.6 to +1.5 points. On the 37 contracts that already had a valid answer, the only scored change was two more correct notices. The three formerly malformed contracts now get answers, but most are wrong, and a wrong answer costs more than none under this scoring. Examples are "United States" or "Master Services Agreement" as governing law where the label is empty.

## Limits

- Four labeled notices are too few to judge the field from the 40-contract run; use the table above it.
- Rules miss unusual wording, such as termination on notice in a month-to-month term.
- Some labels are debatable, for example ones that record a general termination notice.

## Reproduce

~~~bash
.venv/bin/python scripts/measure_renewal_notice.py
.venv/bin/python scripts/compare_contexts.py --contracts 40 --model "Qwen2.5-1.5B-Instruct Q4_K_M"
~~~
