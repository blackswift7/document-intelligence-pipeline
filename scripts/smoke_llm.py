"""Compare three extraction variants on the Stage 3 CUAD development sample."""

import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from document_intelligence.cuad_fields import FIELDS
from document_intelligence.llm_extraction import request_fields
from document_intelligence.pdf_extraction import extract_pdf
from document_intelligence.prepare_cuad import write_json

VARIANTS = ("baseline", "guided_prompt", "guided_ranked")
MODEL = "Qwen/Qwen2.5-1.5B-Instruct-GGUF (Q4_K_M)"


def digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def value_key(field: str, value):
    if isinstance(value, str):
        return " ".join(value.casefold().split())
    if field == "parties" and isinstance(value, list):
        return sorted(value_key(field, re.sub(r'\s*\("[^"()]*"\)\s*$', '', name)) for name in value)
    return value


def score(prediction: dict | None, fields: dict, counts: dict[str, Counter]) -> None:
    for key in FIELDS:
        reference = fields[key]
        if reference["status"] == "unsupported":
            counts[key]["excluded"] += 1
            continue
        counts[key]["eligible"] += 1
        if reference["status"] == "present":
            counts[key]["reference_present"] += 1
        if prediction is None:
            counts[key]["format_failure"] += 1
            continue
        actual = prediction[key]
        if actual is not None:
            counts[key]["predicted_present"] += 1
        if value_key(key, actual) == value_key(key, reference["value"]):
            counts[key]["exact_matches"] += 1
            if reference["status"] == "present":
                counts[key]["exact_present_matches"] += 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8081)
    parser.add_argument("--report", type=Path, default=Path("artifacts/llm/report.json"))
    args = parser.parse_args()
    root = Path("artifacts/llm")
    sample = json.loads(Path("evaluation/pdf_ocr_smoke.json").read_text(encoding="utf-8"))["documents"]
    manifest = json.loads(Path("evaluation/cuad_split.json").read_text(encoding="utf-8"))["contracts"]
    dev_ids = {row["id"] for row in manifest if row["split"] == "development"}
    references = json.loads(Path("data/cuad/development_references.json").read_text(encoding="utf-8"))
    if any(row["split"] != "development" or row["id"] not in dev_ids for row in references):
        raise ValueError("Reference file includes an entry outside the development split")
    by_id = {row["id"]: row["fields"] for row in references}
    report = {
        "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": MODEL, "model_revision": (root / "model-revision").read_text().strip(),
        "model_sha256": digest(root / "model.gguf"), "llama_cpp": "b13368",
        "runtime_archive_sha256": digest(root / "llama.tar.gz"),
        "input_method": "native", "split": "development", "runs": [],
    }
    counts = {variant: {field: Counter() for field in FIELDS} for variant in VARIANTS}
    details = []
    for index, document in enumerate(sample, start=1):
        contract_id = document["id"]
        if contract_id not in dev_ids:
            raise ValueError(f"Contract is outside the development split: {contract_id}")
        pdf = Path(f"data/cuad/pdf-smoke/contract-{index}.pdf")
        if digest(pdf) != document["pdf_sha256"]:
            raise ValueError(f"Unexpected PDF content for {contract_id}")
        pages = extract_pdf(pdf, "native")
        for variant in VARIANTS:
            start = perf_counter()
            result = request_fields(pages, variant, args.port)
            elapsed = round(perf_counter() - start, 3)
            score(result.get("fields"), by_id[contract_id], counts[variant])
            run = {
                "id": contract_id, "pdf_pages": len(pages), "variant": variant,
                "inference_seconds": elapsed, "format_ok": "fields" in result,
                "context_characters": result["context_characters"],
                "usage": result["usage"],
            }
            report["runs"].append(run)
            details.append({**run, **result})
            print(index, variant, run["format_ok"], elapsed, flush=True)
    report["field_counts"] = counts
    write_json(root / "dev_predictions.json", details)
    write_json(args.report, report)
    for variant, fields in counts.items():
        total = sum(field["eligible"] for field in fields.values())
        exact = sum(field["exact_matches"] for field in fields.values())
        print(variant, f"{exact}/{total}", flush=True)


if __name__ == "__main__":
    main()
