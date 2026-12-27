"""Measure how often the text sent to the model contains the labeled evidence.

This needs no model or PDF. It uses the CUAD development text only, and reports two fixed
halves so that a rule tuned on the first half can be checked on the second.
"""

import argparse
import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path

from document_intelligence.cuad_fields import FIELDS
from document_intelligence.llm_extraction import CONTEXT_CHARS, VARIANTS, context_for
from document_intelligence.pdf_extraction import ExtractedPage
from document_intelligence.prepare_cuad import contract_id, write_json

PAGE_CHARS = 3000
STAGE_6 = "stage_6_first_page"


def compact(text: str) -> str:
    return " ".join(text.split())


def half(key: str) -> str:
    return "tune" if hashlib.sha256(key.encode()).digest()[0] % 2 == 0 else "check"


def pseudo_pages(text: str) -> list[ExtractedPage]:
    """Cut the text into page-sized pieces at line ends, since CUAD text has no pages."""
    pages, current = [], ""
    for line in text.splitlines(keepends=True):
        if current and len(current) + len(line) > PAGE_CHARS:
            pages.append(current)
            current = ""
        current += line
    pages.append(current)
    return [ExtractedPage(number, "native", page) for number, page in enumerate(pages, 1)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/cuad"))
    parser.add_argument("--report", type=Path, default=Path("artifacts/page_selection.json"))
    args = parser.parse_args()
    with zipfile.ZipFile(args.data_dir / "benchmark.zip") as archive:
        held_out = {contract_id(item["title"]) for item in json.loads(archive.read("test.json"))["data"]}
        documents = [item for item in json.loads(archive.read("CUADv1.json"))["data"]
                     if contract_id(item["title"]) not in held_out]
    if len(documents) != 408:
        raise ValueError("Expected the 408 development contracts")
    names = {label: field for field, label in FIELDS.items()}
    found = {part: {name: Counter() for name in (STAGE_6, *VARIANTS)} for part in ("tune", "check")}
    labeled = {part: Counter() for part in found}
    for document in documents:
        part = half(contract_id(document["title"]))
        for paragraph in document["paragraphs"]:
            pages = pseudo_pages(paragraph["context"])
            contexts = {name: compact(context_for(pages, strategy)) for name, (_, strategy) in VARIANTS.items()}
            contexts[STAGE_6] = compact(paragraph["context"])[:3000]
            for question in paragraph["qas"]:
                field = names.get(question["id"].split("__")[-1])
                if field is None or not question["answers"]:
                    continue
                labeled[part][field] += 1
                for name, context in contexts.items():
                    found[part][name][field] += any(compact(answer["text"]) in context for answer in question["answers"])
    report = {"split": "development", "contracts": len(documents), "context_characters": CONTEXT_CHARS,
              "labeled": labeled, "evidence_in_context": {
                  part: {name: {field: round(counts[field] / labeled[part][field], 4) for field in FIELDS}
                         for name, counts in rows.items()} for part, rows in found.items()}}
    write_json(args.report, report)
    for part, rows in report["evidence_in_context"].items():
        for name, values in rows.items():
            print(f"{part:6}{name:20}" + "  ".join(f"{field}={value:.3f}" for field, value in values.items()))


if __name__ == "__main__":
    main()
