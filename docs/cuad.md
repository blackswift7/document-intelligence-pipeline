**English** · [فارسی](fa/cuad.md)

# CUAD v1 data and evaluation design

CUAD v1 is published by The Atticus Project under CC BY 4.0. Attribute the original dataset and identify changes when sharing the derived manifest. The project normalizes selected annotations and assigns development and test roles from the official benchmark partition.

- [Official dataset and attribution](https://www.atticusprojectai.org/cuad/)
- [Hendrycks et al., CUAD, NeurIPS 2021](https://arxiv.org/abs/2103.06268)
- [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Reproduce the manifest

From the repository root, first install the project as described in the README, then run:

```bash
.venv/bin/python -m document_intelligence.prepare_cuad --fetch
git diff --exit-code -- evaluation/cuad_split.json
.venv/bin/python -m unittest discover -s tests -v
```

The adapter fetches the pinned benchmark archive, master CSV, and PDF and TXT inventories. It verifies the benchmark archive SHA-256, canonicalizes source names, applies two explicit release-specific aliases, and rejects duplicate identifiers or a split with overlapping contracts. The manifest contains source paths and aggregate label counts. The PDF and TXT payloads are not downloaded by this step. The pinned TXT inventory has 200 matching paths; the other 310 contracts have a null TXT path. The PDF inventory provides a path for every contract.

The official train partition supplies 408 development contracts; the official test partition supplies 102 final test contracts. The adapter checks for identical normalized full benchmark contexts across partitions. Near-duplicate wording and alternate versions have not been adjudicated. Configure prompts and preprocessing using development references only. Reserve test references for evaluation after configurations are frozen.

## Reference values

| Output field | Reference annotation | Representation |
| --- | --- | --- |
| document_name | Document Name | Whitespace-normalized text |
| parties | Parties | Semicolon-delimited list, retaining source role qualifiers |
| agreement_date | Agreement Date | ISO date from the release's US-style dates; two-digit years use the Python strptime pivot (00–68 map to 2000–2068; 69–99 to 1969–1999) |
| governing_law | Governing Law | Whitespace-normalized text |
| renewal_notice_period | Notice Period To Terminate Renewal | Positive integer and unit for a single unambiguous duration |

Every reference carries the source CSV value and evidence. A blank answer has status missing; a nonblank answer that cannot be normalized has status unsupported. Distinct notice durations and redacted/incomplete dates remain available as raw annotations. Evidence page numbers and PDF-based verification are future extraction work.

Generated development and test references are written separately under ignored data/cuad/. Keep data payloads, references and credentials out of Git. The generated manifest records the pinned input URLs and benchmark digest.
