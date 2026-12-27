**English** · [فارسی](fa/evidence_validation.md)

# Pydantic validation and page evidence

The validator audits five extracted fields independently. Strict Pydantic adapters check nonblank strings, at least two distinct parties, an ISO calendar date, and a positive integer notice period with a supported unit. A separate evidence pass requires a literal source span and an applicable field rule. This keeps a bad value from removing valid sibling fields.

| Status | Meaning | Accepted value |
| --- | --- | --- |
| verified | Valid shape and a source span satisfies the evidence rule | Normalized value |
| missing | Null or absent prediction | null |
| invalid | Type, date, number, unit, or list constraint failed | null |
| unsupported | Valid shape, but no witness or the supplied citation failed | null |

Evidence consists of the physical 1-based PDF page and the source quote with whitespace collapsed. A caller may supply a JSON object mapping field names to page/quote records. A supplied quote must appear on its stated page and contain a witness for that field. Without a citation, the verifier selects the first matching page in source order. A bad supplied citation is rejected without replacing it with a different page.

The rules search opening headings for contract titles, nearby names in party-introduction text, explicit dates following an agreement-date cue near the start, applicable-law wording followed by a jurisdiction, and notice text that ties one numeric duration to preventing renewal. These are conservative text rules. They can miss unusual wording, split clauses, dates written entirely in words, and OCR errors. An accepted party witness can establish that the named entities occur in an introduction without establishing that the list is complete or that aliases match the dataset's conventions. The verifier has no semantic adjudication of contradictory clauses. Keep the candidate and reason for review when a value is withheld.

## Run the audit

Install the project again after pulling this branch to pick up the pinned Pydantic dependency. Use a five-field JSON prediction from the Stage 4 CLI or another producer:

~~~bash
.venv/bin/python -m pip install -e .
.venv/bin/python -m document_intelligence.validate_extraction input.pdf prediction.json
.venv/bin/python -m document_intelligence.validate_extraction input.pdf prediction.json --citations citations.json
.venv/bin/python -m unittest discover -s tests -v
~~~

Use the --method ocr flag when matching OCR text instead of the native PDF layer. JSON includes accepted values, per-field outcomes, and unexpected keys.

## Development replay

Run the [Stage 4 development smoke script](llm_baseline.md) first if its saved predictions are unavailable. The audit itself runs offline with the three source PDFs, their manifest and development references, and the nine saved responses. It checks PDF hashes, avoids the held-out split, and retains individually valid fields from JSON objects that failed Stage 4's all-fields format check.

~~~bash
.venv/bin/python scripts/smoke_evidence.py
~~~

On the checked-in run, 23 of 45 candidate slots were accepted, 14 had insufficient evidence, 2 failed schema validation, and 6 were missing. The 23 accepted citations passed a second check when submitted explicitly; all 23 mutated quotes were rejected. Of the 23 accepted values, 18 matched their CUAD values by the Stage 4 comparison and 5 differed, all in parties. These differences are reference disagreements. No reviewer adjudicated them as hallucinations. See the [aggregated development report](../evaluation/evidence_dev_smoke.json). Raw predictions, quotes, and detailed audits stay in ignored directories.
