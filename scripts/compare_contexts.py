"""Compare context strategies with the local text model on development contracts.

Predictions are checkpointed per contract, so an interrupted run resumes and an added
variant reuses the earlier ones. Each run is scored twice:
with the earlier exact rule and with the normalized rule in scoring.py.
"""

import argparse
import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from time import perf_counter

from pydantic import ValidationError

from document_intelligence.cuad_fields import FIELDS
from document_intelligence.llm_extraction import CONTEXT_CHARS, extract_fields, request_fields
from document_intelligence.pdf_extraction import extract_pdf
from document_intelligence.prepare_cuad import write_json
from document_intelligence.scoring import field_counts, is_scorable, party_overlap, ratios
from document_intelligence.validate_extraction import FIELD_ADAPTERS
from benchmark_modalities import source_pdf
from measure_page_selection import half
from smoke_llm import digest, value_key

VARIANTS = ("guided_prompt", "guided_ranked", "guided_fields", "combined")
COMBINED_SOURCES = ("llm_extraction.py", "renewal_notice.py", "page_selection.py")
ROOT = Path("artifacts/contexts")


def sample(size: int, part: str = "check", skip: int = 0) -> list[dict]:
    """Take a fixed pseudo-random sample; the "check" half is not used to tune rules."""
    contracts = json.loads(Path("evaluation/cuad_split.json").read_text())["contracts"]
    pool = [item for item in contracts if item["split"] == "development" and half(item["id"]) == part]
    return sorted(pool, key=lambda item: hashlib.sha256(("sample" + item["id"]).encode()).digest())[skip:skip + size]


def is_valid(field: str, value) -> bool:
    try:
        FIELD_ADAPTERS[field].validate_python(value, strict=True)
    except ValidationError:
        return False
    return True


def exact_counts(field: str, value, answered: bool, reference: dict) -> dict:
    present = reference["status"] == "present"
    valid = answered and (value is None or is_valid(field, value))
    exact = int(valid and value_key(field, value) == value_key(field, reference["value"]))
    hit = exact * int(present)
    return {"eligible": 1, "exact": exact, "tp": hit, "fp": int(value is not None) - hit, "fn": int(present) - hit}


def predict(path: Path, contract: dict, variants: list[str], combined_version: str, port: int) -> dict:
    """Run only the variants missing from the checkpoint, or a combined run from older code."""
    row = json.loads(path.read_text()) if path.exists() else {"id": contract["id"], "variants": {}}
    missing = [name for name in variants if name not in row["variants"] or (
        name == "combined" and row["variants"][name].get("version") != combined_version)]
    if missing:
        pages = extract_pdf(source_pdf(contract), "native")
        for name in missing:
            start = perf_counter()
            result = extract_fields(pages, port) if name == "combined" else request_fields(pages, name, port)
            row["variants"][name] = {**result, "seconds": round(perf_counter() - start, 3)}
            if name == "combined":
                row["variants"][name]["version"] = combined_version
        write_json(path, row)
    return row


def tally(rows: list[dict], references: dict, variant: str) -> dict:
    exact = {field: Counter() for field in FIELDS}
    normalized = {field: Counter() for field in FIELDS}
    overlap, malformed, seconds = Counter(), 0, 0.0
    for row in rows:
        result = row["variants"][variant]
        fields = result.get("fields")
        malformed += fields is None
        seconds += result["seconds"]
        for field in FIELDS:
            reference = references[row["id"]][field]
            value = (fields or {}).get(field)
            if reference["status"] != "unsupported":
                exact[field].update(exact_counts(field, value, fields is not None, reference))
            if is_scorable(field, reference):
                valid = fields is not None and (value is None or is_valid(field, value))
                normalized[field].update(field_counts(field, value, valid, reference))
        if is_scorable("parties", references[row["id"]]["parties"]):
            overlap.update(party_overlap((fields or {}).get("parties"), True, references[row["id"]]["parties"]))

    def summary(counts):
        micro = {key: sum(field[key] for field in counts.values()) for key in ("eligible", "exact", "tp", "fp", "fn")}
        return {"micro": ratios(micro), "fields": {
            field: ratios({key: count[key] for key in micro}) for field, count in counts.items()}}
    return {"exact_rule": summary(exact), "normalized_rule": summary(normalized),
            "party_names": ratios({key: overlap[key] for key in ("tp", "fp", "fn")}),
            "malformed_responses": malformed, "inference_seconds": round(seconds, 1)}


def interval(rows, references, before: str, after: str, draws: int = 2000) -> list[float]:
    """Bootstrap contracts to show how much the F1 difference depends on the sample."""
    per_row = [{name: Counter(tally([row], references, name)["normalized_rule"]["micro"]) for name in (before, after)}
               for row in rows]
    rng, gains = random.Random(42), []

    def f1(picked, name):
        tp, fp, fn = (sum(row[name][key] or 0 for row in picked) for key in ("tp", "fp", "fn"))
        return 2 * tp / (2 * tp + fp + fn)
    for _ in range(draws):
        picked = rng.choices(per_row, k=len(per_row))
        gains.append(f1(picked, after) - f1(picked, before))
    gains.sort()
    return [round(gains[int(draws * 0.025)], 4), round(gains[int(draws * 0.975)], 4)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contracts", type=int, default=40)
    parser.add_argument("--skip", type=int, default=0, help="Leave out this many contracts that were used before")
    parser.add_argument("--part", choices=("tune", "check"), default="check", help="Development half to sample")
    parser.add_argument("--model", required=True, help="Model name to record in the report")
    parser.add_argument("--weights", type=Path, default=Path("artifacts/llm/model.gguf"))
    parser.add_argument("--variants", nargs="+", choices=VARIANTS, default=list(VARIANTS),
                        help="The last one is compared with each of the others")
    parser.add_argument("--port", type=int, default=8081)
    parser.add_argument("--report", type=Path, default=ROOT / "report.json")
    args = parser.parse_args()
    weights = digest(args.weights)
    selector = digest(Path("src/document_intelligence/page_selection.py"))
    package = Path("src/document_intelligence")
    combined_version = hashlib.sha256(b"".join((package / name).read_bytes() for name in COMBINED_SOURCES)).hexdigest()
    folder = ROOT / f"{weights[:12]}-{selector[:12]}"
    rows = []
    selected = sample(args.contracts, args.part, args.skip)
    for number, contract in enumerate(selected, 1):
        rows.append(predict(folder / f"{contract['id']}.json", contract, args.variants, combined_version, args.port))
        print(f"{number}/{len(selected)}", *(f"{name}={rows[-1]['variants'][name]['seconds']}s" for name in args.variants),
              flush=True)
    references = {row["id"]: row["fields"]
                  for row in json.loads(Path("data/cuad/development_references.json").read_text())}
    results = {variant: tally(rows, references, variant) for variant in args.variants}
    report = {"split": "development", "part": args.part, "skipped": args.skip, "contracts": len(rows), "contract_ids": [row["id"] for row in rows],
              "model": args.model, "weights_sha256": weights, "page_selection_sha256": selector,
              "context_characters": CONTEXT_CHARS, "results": results,
              "normalized_f1_gain_95_interval": {
                  f"{args.variants[-1]}_vs_{name}": interval(rows, references, name, args.variants[-1])
                  for name in args.variants[:-1]}}
    if "combined" in args.variants:
        report["combined_sources_sha256"] = combined_version
    write_json(args.report, report)
    for name, result in results.items():
        print(name, "exact F1", result["exact_rule"]["micro"]["f1"], "normalized F1",
              result["normalized_rule"]["micro"]["f1"], "malformed", result["malformed_responses"])
        print("   ", {field: value["f1"] for field, value in result["normalized_rule"]["fields"].items()},
              "party names", result["party_names"]["f1"])
    print(report["normalized_f1_gain_95_interval"])


if __name__ == "__main__":
    main()
