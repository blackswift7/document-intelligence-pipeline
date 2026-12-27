**English** · [فارسی](fa/pdf_ocr.md)

# PDF text and OCR baseline

The native path uses Poppler to read the PDF text layer. The OCR path renders a grayscale page with Poppler and reads the pixels with English Tesseract. These independent paths show how each behaves when the PDF text layer is empty or incorrect. OCR runs on CPU and has no API dependency.

Each path returns JSON records with a physical, 1-based page number, the method, and the extracted text. Blank pages are retained. For OCR, only one rendered page is kept in memory at a time, and Tesseract is limited to one OpenMP thread. Each tool invocation has a 60-second timeout. The default 300 DPI trades compute time for clearer small print. Poppler's default text order and Tesseract's page segmentation can differ on tables and multi-column layouts.

## Setup and usage

In the Ubuntu Codespace, from the repository root:

~~~bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends poppler-utils tesseract-ocr tesseract-ocr-eng
.venv/bin/python -m pip install -e .
.venv/bin/python -m document_intelligence.pdf_extraction input.pdf --method native --max-pages 2
.venv/bin/python -m document_intelligence.pdf_extraction input.pdf --method ocr --max-pages 2 --dpi 300
.venv/bin/python -m unittest discover -s tests -v
~~~

Omit the page cap to extract the full PDF. If Poppler or Tesseract is absent, dependent integration tests are skipped. The OCR test requires the English Tesseract model.

## Development smoke experiment

~~~bash
.venv/bin/python scripts/smoke_pdf_ocr.py
~~~

The script selects the lowest development contract ID from each of the three CUAD source parts, downloads the pinned PDFs, and compares the first two pages of each. It does not read final-test references. It writes the PDFs and extracted text to ignored paths under data/cuad/pdf-smoke/. The summary goes to artifacts/pdf_ocr_smoke.json by default. The [checked-in run](../evaluation/pdf_ocr_smoke.json) captures the versions, PDF hashes, timings, character counts and paired token overlap for the Codespace run.

Token agreement is twice the number of shared tokens divided by the combined token count, counting repeated tokens. The comparison ignores order and capitalization; mutual omissions can still score highly. These observations measure pipeline behavior and runtime on six development pages. Hand-transcribed references and more representative sampling would be needed for an OCR accuracy estimate.
