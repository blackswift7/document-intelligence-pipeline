**English** · [فارسی](fa/architecture.md)

# Architecture

~~~mermaid
flowchart LR
    PDF[Contract PDF] --> N[Poppler native text]
    PDF --> R[Rendered page]
    R --> O[Tesseract OCR]
    N --> P[Page-numbered text]
    O --> P
    P --> L[Local text model]
    L --> C[Candidate JSON]
    U[Supplied JSON] --> C
    C --> V[Strict Pydantic validation]
    P --> E[Field-specific page evidence]
    V --> E
    E --> A[Accepted JSON and audit]
    A --> D[Private review demo]
    R --> M[Direct vision input in benchmark]
~~~

## Data boundaries

| Component | Input | Output |
| --- | --- | --- |
| Extraction | Local PDF, method and page cap | Physical page number, method and extracted text |
| Text inference | Page text and a bounded prompt | Raw model JSON and format diagnostics |
| Validation | One candidate per field | Typed value, missing value, or validation error |
| Evidence | Typed values and the original extracted pages | Quoted source text with a physical page number or an unsupported decision |
| Demo | Synthetic fixture or uploaded PDF and candidates | Accepted JSON, candidate status, and selectable page excerpts |
| Benchmark | Frozen CUAD partition and method configuration | Aggregate exact matches, precision/recall/F1, timings and evidence proxy |

The CLI and demo call the same extraction and audit modules. The demo reads the uploaded PDF from a bounded temporary file and discards it immediately after page extraction. Model requests use loopback within the same machine. The browser only renders returned contract strings as text. The demo works with a supplied candidate JSON so field validation and evidence can be evaluated independently of inference.

## Failure handling

A field can be verified, missing, invalid, or unsupported. The last three states produce a null accepted value, with the original candidate preserved in the audit where available. Supporting quotes are checked on their physical page, using whitespace-normalized text. The rules establish locally observed support under explicitly described patterns. They can miss paraphrases or accept names without establishing that the party list is complete.

Data preparation checks source identities, exact cross-partition overlap and a pinned benchmark digest. Development guided prompt choices. The held-out multimodal workflow predicts first and reads labels during scoring. It evaluates a first-page budget, so a valid annotation outside the input can reduce recall. See the [experiment protocol and results](modalities.md) and [trade-offs](tradeoffs.md).
