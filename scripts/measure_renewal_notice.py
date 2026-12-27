"""Score the renewal-notice rules on the CUAD development text, without a model or PDF."""

import argparse
import json
import zipfile
from collections import Counter
from pathlib import Path

from document_intelligence.prepare_cuad import contract_id, write_json
from document_intelligence.renewal_notice import find_notice
from document_intelligence.scoring import field_counts, is_scorable, ratios
from measure_page_selection import half, pseudo_pages

FIELD = "renewal_notice_period"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/cuad"))
    parser.add_argument("--part", choices=("tune", "check"), action="append", help="Default: both halves")
    parser.add_argument("--report", type=Path, default=Path("artifacts/renewal_notice.json"))
    args = parser.parse_args()
    references = {row["id"]: row["fields"][FIELD]
                  for row in json.loads((args.data_dir / "development_references.json").read_text())}
    with zipfile.ZipFile(args.data_dir / "benchmark.zip") as archive:
        documents = json.loads(archive.read("CUADv1.json"))["data"]
    counts = {part: Counter() for part in args.part or ("tune", "check")}
    for document in documents:
        key = contract_id(document["title"])
        part = half(key)
        if key not in references or part not in counts or not is_scorable(FIELD, references[key]):
            continue
        text = "\n".join(paragraph["context"] for paragraph in document["paragraphs"])
        clause = find_notice(pseudo_pages(text))
        value = {"value": clause.value, "unit": clause.unit} if clause else None
        counts[part].update(field_counts(FIELD, value, True, references[key]))
    report = {"split": "development", "results": {
        part: ratios({key: count[key] for key in ("eligible", "exact", "tp", "fp", "fn")})
        for part, count in counts.items()}}
    write_json(args.report, report)
    print(json.dumps(report["results"], indent=2))


if __name__ == "__main__":
    main()
