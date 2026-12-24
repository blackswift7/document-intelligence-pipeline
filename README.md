# document-intelligence-pipeline
Learning project: extracting and validating structured data from commercial contracts, with reproducible evaluations.

## Development setup

Use Python 3.11 or newer. In GitHub Codespaces or another Bash environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/document-intelligence --version
.venv/bin/python -m unittest discover -s tests -v
```

On Windows with PowerShell, create the environment with `python -m venv .venv` and use `.venv\Scripts\python.exe` and `.venv\Scripts\document-intelligence.exe` for the remaining commands.

The initial CLI verifies installation. Contract extraction and evaluation are scheduled for later stages. Keep credentials, contract datasets, and generated outputs outside Git.

## CUAD evaluation data

See the [CUAD data and evaluation design](docs/cuad.md) for the five reference fields and reproducible development/test manifest.

## PDF text extraction and OCR

See the [PDF and OCR baseline](docs/pdf_ocr.md) for tool setup, CLI examples, and the CUAD development smoke experiment.

## Local LLM extraction

See the [local LLM baseline](docs/llm_baseline.md) for running Qwen on CPU and comparing prompts on CUAD development contracts.

## Validation and project decisions

See [validation and page evidence](docs/evidence_validation.md) and the [project trade-offs](docs/tradeoffs.md).

## Paired modality benchmark

See the [first-page benchmark protocol](docs/modalities.md) for the development pilot, held-out scoring rules, and reproduction commands.
