**English** · [فارسی](fa/demo.md)

# Contract review demo

## Start privately

Run the README setup and start the demo:

~~~bash
.venv/bin/python -m document_intelligence.demo --port 8765
~~~

Open the printed loopback address locally. In Codespaces, use the Ports panel to forward port 8765 with **Private** visibility and open it while signed into GitHub. Stop the Python server with Ctrl+C and stop the Codespace after use to conserve compute allowance. This is a single-user workspace demo and serves no public deployment.

## Review a result

1. The synthetic **Services Agreement** loads automatically. The **Field review** shows a verified title, parties and date, plus an unsupported governing-law candidate and an invalid string-valued notice period. No model or PDF binaries are needed for this example.
2. Select an evidence page next to a verified field. **Source text** opens that page and highlights its quote. Numbered buttons let you read the other pages.
3. Use **Copy JSON** to copy only accepted values. A withheld or missing field appears as a JSON null. Candidate values and review states stay visible separately.

## Use a PDF

Install Poppler and, for OCR, Tesseract and its English language data using the [PDF/OCR guide](pdf_ocr.md). Select a PDF and choose native text or OCR. The demo accepts files up to 8 MiB and processes the first 150 physical pages of native text, or the first 12 with OCR. Later pages are outside the evidence search. The source panel shows extracted text with physical page numbers. PDF layout is outside this view.

You can either paste a candidate object into **Supply candidate JSON** or leave it empty to run the local model. This example candidate object illustrates all five keys:

~~~json
{
  "document_name": "Services Agreement",
  "parties": ["Northline Studio LLC", "Harbor Systems Inc."],
  "agreement_date": "2024-06-03",
  "governing_law": "New York",
  "renewal_notice_period": {"value": 60, "unit": "days"}
}
~~~

For inference, start the Qwen llama.cpp server from the [local model guide](llm_baseline.md) in another terminal. Keep its port private. The demo uses port 8081 by default, configurable via --model-port. It uses the guided prompt with [passages selected from the whole document](page_selection.md) for four fields and [text rules](renewal_notice.md) for the renewal notice, leaves out [answers the text does not support](results.md), and accepts only fields that pass the existing audit. No external inference API is called.

The server binds to loopback. Uploaded PDF bytes are processed in a temporary directory, removed after extraction, and excluded from the repository. Results remain in the browser response. This prototype is a single-user workspace demo. A public deployment would require a separate security and operations design. Use trusted PDFs and the authenticated private workspace.
