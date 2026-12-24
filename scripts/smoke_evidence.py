"""Replay saved Stage 4 model responses against native CUAD development pages."""

import argparse
import json
from collections import Counter
from pathlib import Path

import pydantic

from document_intelligence.pdf_extraction import extract_pdf
from document_intelligence.prepare_cuad import write_json
from document_intelligence.validate_extraction import audit_prediction
from smoke_llm import digest, value_key


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", type=Path, default=Path("artifacts/llm/dev_predictions.json"))
    parser.add_argument("--report", type=Path, default=Path("artifacts/evidence/report.json"))
    args = parser.parse_args()
    sample = json.loads(Path("evaluation/pdf_ocr_smoke.json").read_text(encoding="utf-8"))["documents"]
    split = json.loads(Path("evaluation/cuad_split.json").read_text(encoding="utf-8"))["contracts"]
    development = {row["id"] for row in split if row["split"] == "development"}
    references = json.loads(Path("data/cuad/development_references.json").read_text(encoding="utf-8"))
    if any(row["id"] not in development or row["split"] != "development" for row in references):
        raise ValueError("An evaluation reference is outside the development split")
    by_id = {row["id"]: row["fields"] for row in references}
    sources = {}
    for number, contract in enumerate(sample, 1):
        key = contract["id"]
        path = Path(f"data/cuad/pdf-smoke/contract-{number}.pdf")
        if key not in development or digest(path) != contract["pdf_sha256"]:
            raise ValueError(f"Incorrect or non-development source: {key}")
        sources[key] = extract_pdf(path, "native")

    runs = json.loads(args.predictions.read_text(encoding="utf-8"))
    summary, details, totals = [], [], Counter()
    for run in runs:
        key = run["id"]
        if key not in sources:
            raise ValueError(f"Prediction is outside the selected development sample: {key}")
        row = {"id": key, "variant": run["variant"]}
        try:
            if run["finish_reason"] != "stop":
                raise ValueError("Incomplete generation")
            prediction = json.loads(run["raw"])
            if not isinstance(prediction, dict):
                raise ValueError("Response is not a JSON object")
        except (ValueError, TypeError):
            summary.append({**row, "invalid_document_format": True})
            totals["invalid_document_format"] += 1
            continue

        audit = audit_prediction(prediction, sources[key])
        verified_citations = {name: result.evidence.model_dump() for name, result in audit.fields.items()
                              if result.evidence is not None}
        roundtrip = audit_prediction(prediction, sources[key], verified_citations)
        mutated = {name: {**claim, "quote": claim["quote"] + " [absent smoke-test marker]"}
                   for name, claim in verified_citations.items()}
        rejected = audit_prediction(prediction, sources[key], mutated)
        for name in verified_citations:
            if roundtrip.fields[name].status != "verified" or rejected.fields[name].reason != "quote_not_on_page":
                raise AssertionError(f"Citation round-trip or mutation check failed: {key}/{name}")
        totals["verified_citation_replays"] += len(verified_citations)
        totals["rejected_quote_mutations"] += len(mutated)
        statuses, comparisons, ground_truth = {}, {}, Counter()
        for name, result in audit.fields.items():
            statuses[name] = result.status
            totals[result.status] += 1
            if result.status not in {"verified", "unsupported"}:
                continue
            reference = by_id[key][name]
            if reference["status"] == "unsupported":
                continue
            correct = value_key(name, result.candidate) == value_key(name, reference["value"])
            key_name = f"{result.status}_{'reference_match' if correct else 'reference_mismatch'}"
            comparisons[name] = key_name
            ground_truth[key_name] += 1
            totals[key_name] += 1
        summary.append({**row, "statuses": statuses, "candidate_reference_comparison": comparisons,
                        "candidate_reference_counts": ground_truth})
        details.append({**row, **audit.model_dump(mode="json")})
    write_json(Path("artifacts/evidence/dev_audits.json"), details)
    write_json(args.report, {
        "split": "development", "documents": len(sources), "prediction_runs": len(runs),
        "pydantic": pydantic.__version__,
        "predictions_sha256": digest(args.predictions), "totals": totals, "runs": summary,
    })
    print(json.dumps(totals, sort_keys=True))


if __name__ == "__main__":
    main()
