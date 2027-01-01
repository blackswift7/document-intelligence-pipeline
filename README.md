**English** · [فارسی](README.fa.md)

# Document Intelligence Pipeline

[![Tests](https://github.com/blackswift7/document-intelligence-pipeline/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/blackswift7/document-intelligence-pipeline/actions/workflows/tests.yml)

An end-to-end Python portfolio project that turns commercial contract PDFs into structured JSON with page-level evidence. It compares native PDF text, OCR and direct image input, and keeps model candidates separate from values accepted by the evidence policy.

**[Open the live page](https://blackswift7.github.io/document-intelligence/)** to browse saved results from real contracts, with no installation.

![Contract review demo with verified and withheld fields, accepted JSON, and source text](docs/images/demo.png)

## Results

Final test on the 102 held-out contracts, run once after the pipeline was frozen, with normalized scoring:

| | Precision | Recall | F1 |
| --- | ---: | ---: | ---: |
| First version, 1.5B model | 58.6% | 58.5% | 58.6% |
| Current version, 1.5B model | 72.9% | 72.3% | 72.6% |
| Current version, 7B model | 80.3% | 76.5% | **78.3%** |

The 95% interval for the final F1 is 74.0% to 82.4%. About one answer in five is still wrong, so a person should review them. F1 on development contracts was higher, 84.1%, so use the final test when you quote a result.

The closest published study reports 0.66-0.77 for basic and 0.80-0.84 for improved methods with larger models, on a similar but not identical task.

[Results and comparison](docs/results.md) · [Change log](CHANGELOG.md) · [Simple report](docs/report.md)

## Run the demo

Use Python 3.11 or newer. The latest development checks ran in a two-core Ubuntu Codespace. From the repository root:

~~~bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m document_intelligence.demo
~~~

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). In Codespaces, open port **8765** in the Ports panel and keep its visibility **Private**. The built-in synthetic example displays accepted JSON, withheld values, and highlighted source excerpts without Poppler, Tesseract or a running model. For PDF upload and optional local inference, follow the [demo guide](docs/demo.md).

On Windows PowerShell, create the environment with the command below and use the Windows virtual environment executable for the remaining commands. PDF and OCR commands were exercised on Ubuntu and require the system tools on PATH.

~~~powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe -m document_intelligence.demo
~~~

## Use it on your own PDF

1. Install Poppler and Tesseract: [PDF and OCR guide](docs/pdf_ocr.md).
2. Download the free Qwen model and start its server: [local model guide](docs/llm_baseline.md).
3. In another terminal, run the command below. Add `--method ocr` for a scanned PDF.

~~~bash
.venv/bin/python -m document_intelligence.llm_extraction input.pdf
~~~

It prints the five fields as JSON. Answers the contract does not support become null and are listed separately. The contract text stays on your machine.

## Test the system

~~~bash
.venv/bin/python -m unittest discover -s tests -v
~~~

This runs the automated tests. Tests that need Poppler or Tesseract are skipped when those tools are missing. GitHub runs the same tests on every push with both installed. To measure answer quality on real contracts, see "Reproduce" in the [results](docs/results.md).

## Pipeline

1. Extract native text with Poppler or render pages and apply English Tesseract OCR. Preserve physical, 1-based page numbers.
2. Ask the local text model for the document name, contracting parties, agreement date and governing law, and find the renewal notice period with text rules. Explicit nulls represent absent evidence in the supplied context.
3. Leave a field empty when the contract's wording does not support the model's answer.
4. Check types with Pydantic and verify source spans with field-specific rules. Return accepted JSON and an audit record for each field.
5. Evaluate independent input routes on a frozen CUAD split. The multimodal benchmark uses direct image input alongside native text and OCR text with the same model.

See the [architecture and design boundaries](docs/architecture.md) for the full data flow.

## Earlier baseline on held-out contracts

This older test used a different model, only the first page, and stricter scoring, so it is not directly comparable with the results above.

The CUAD split contains **408 development contracts** and **102 held-out contracts**. The paired comparison used SmolVLM-500M-Instruct, the **first page of every held-out contract**, and 501 eligible contract-level annotations. These are development-stage baseline results.

| Input route | Precision | Recall | F1 | Exact field accuracy | Inference + input time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native PDF text | 16.56% | 20.83% | 18.45% | 15.97% | 1,036.3 s |
| OCR text | 13.87% | 17.19% | 15.35% | 13.17% | 1,238.5 s |
| Direct page image | 5.66% | 6.51% | 6.05% | 4.99% | 1,578.2 s |

Native text led this benchmark. A first-page crop can omit the answer, and the same result does not establish how a larger vision model or full-document context would perform. The test report records field-level values, incomplete responses, and a conservative unverified-claim proxy. Repeated scoring of the same predictions reproduced the report byte-for-byte. [Protocol](docs/modalities.md) · [Held-out metrics](evaluation/modalities_test.json)

## More documentation

- [CUAD data, labels and split](docs/cuad.md)
- [Native PDF and OCR baseline](docs/pdf_ocr.md)
- [Local Qwen extraction and development experiment](docs/llm_baseline.md)
- [Strict field validation and source evidence](docs/evidence_validation.md)
- [Paired multimodal benchmark and runner usage](docs/modalities.md)
- [Whole-document passage selection and normalized scoring](docs/page_selection.md)
- [Renewal-notice rules and constrained model output](docs/renewal_notice.md)
- [Larger model and shorter answers](docs/model_choice.md)
- [Decisions and trade-offs](docs/tradeoffs.md)

The repository keeps source code, specifications and aggregate reports. Downloaded PDFs, raw predictions, model weights and temporary outputs belong in ignored local paths. The current demo is a prototype for review, with English OCR and rule-based evidence. Accepted quotes can still miss a party or fail to resolve contradictory clauses, so the audit is an aid for inspection.

## Data attribution

CUAD v1 was published by The Atticus Project under CC BY 4.0. This project derives a five-field reference schema, split manifest and aggregate results from the source. It cites Hendrycks et al., *CUAD: An Expert-Annotated NLP Dataset for Legal Contract Review*, NeurIPS 2021. [Dataset](https://www.atticusprojectai.org/cuad/) · [Paper](https://arxiv.org/abs/2103.06268) · [Data license](https://creativecommons.org/licenses/by/4.0/)

## License

The code is available under the [MIT License](LICENSE). CUAD data and the models have their own licenses. The demo includes [Bootstrap](https://getbootstrap.com/), also under the MIT License.
