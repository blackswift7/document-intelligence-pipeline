"""Reconcile the pinned CUAD release and generate evaluation inputs."""

import argparse
import csv
import hashlib
import json
import re
import zipfile
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

from document_intelligence.cuad_fields import FIELDS, reference_fields

HF_REVISION = "a3c393f5d103fd0c516374e4fdff676c8176dcb1"
GITHUB_REVISION = "67faa0e6023b04fcaae6cc09497ab00e5d63a2a2"
BENCHMARK_SHA256 = "f8161d18bea4e9c05e78fa6dda61c19c846fb8087ea969c172753bc2f45b999a"
HF_ROOT = "https://huggingface.co"
HF_REPO = "datasets/theatticusproject/cuad"
SOURCES = {
    "benchmark.zip": f"https://raw.githubusercontent.com/The-Atticus-Project/cuad/{GITHUB_REVISION}/data.zip",
    "master_clauses.csv": f"{HF_ROOT}/{HF_REPO}/resolve/{HF_REVISION}/CUAD_v1/master_clauses.csv",
    **{
        f"{ext}.json": f"{HF_ROOT}/api/{HF_REPO}/tree/{HF_REVISION}/CUAD_v1/full_contract_{ext}?recursive=true&limit=1000"
        for ext in ("pdf", "txt")
    },
}
# Release-specific spelling differences observed across the asset and label sources.
ALIASES = {
    "kalloinc11032011ex101strategicallianceagreementpdf":
        "kalloinc11032011ex101strategicallianceagreement",
    "harpoontherapeuticsinc2020031210kex101812051356ex1018developmentagreementoptionagreement":
        "harpoontherapeuticsinc2020031210kex101812051356ex1018developmentagreement",
}


def contract_id(name: str) -> str:
    stem = re.sub(r"\.(pdf|txt)$", "", name.strip(), flags=re.I)
    key = re.sub(r"[^a-z0-9]", "", stem.casefold())
    return ALIASES.get(key, key)


def index(records, name):
    result = {}
    for record in records:
        key = contract_id(name(record))
        if not key or key in result:
            raise ValueError(f"Empty or duplicate contract identifier: {name(record)}")
        result[key] = record
    return result


def fetch_missing(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for filename, url in SOURCES.items():
        destination = folder / filename
        if destination.exists():
            continue
        with urlopen(url, timeout=90) as response:
            if response.headers.get("Link"):
                raise ValueError(f"Paginated inventory needs review: {filename}")
            content = response.read()
        temporary = destination.with_suffix(".part")
        temporary.write_bytes(content)
        temporary.replace(destination)


def source_assets(folder: Path, ext: str) -> dict:
    entries = json.loads((folder / f"{ext}.json").read_text(encoding="utf-8"))
    files = [entry for entry in entries if entry["type"] == "file"
             and entry["path"].lower().endswith(f".{ext}")]
    return index(files, lambda entry: Path(entry["path"]).name)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def prepare(folder: Path, manifest_path: Path) -> dict:
    archive_path = folder / "benchmark.zip"
    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    if digest != BENCHMARK_SHA256:
        raise ValueError(f"Unexpected benchmark SHA-256: {digest}")
    with zipfile.ZipFile(archive_path) as archive:
        benchmark = {
            name: index(json.loads(archive.read(name))["data"], lambda item: item["title"])
            for name in ("CUADv1.json", "train_separate_questions.json", "test.json")
        }
    with (folder / "master_clauses.csv").open(encoding="utf-8-sig", newline="") as file:
        rows = index(csv.DictReader(file), lambda row: row["Filename"])
    pdfs, texts = (source_assets(folder, ext) for ext in ("pdf", "txt"))
    full = benchmark["CUADv1.json"]
    dev = set(benchmark["train_separate_questions.json"])
    test = set(benchmark["test.json"])
    if (len(dev), len(test)) != (408, 102) or dev & test or dev | test != full.keys():
        raise ValueError("The official train/test split does not partition the benchmark")
    if rows.keys() != full.keys() or pdfs.keys() != full.keys() or texts.keys() - full.keys():
        raise ValueError("The pinned release contains unresolved contract identifiers")

    fingerprints = {}
    for key, document in full.items():
        contexts = sorted({" ".join(item["context"].split()).casefold()
                           for item in document["paragraphs"]})
        fingerprint = hashlib.sha256("\n".join(contexts).encode()).hexdigest()
        split = "test" if key in test else "development"
        if fingerprints.setdefault(fingerprint, split) != split:
            raise ValueError(f"Identical contract context crosses partitions: {key}")

    rows_out = []
    contracts = []
    counts = {split: {field: Counter() for field in FIELDS} for split in ("development", "test")}
    for key in sorted(full):
        split = "test" if key in test else "development"
        fields = reference_fields(rows[key])
        for field, reference in fields.items():
            counts[split][field][reference["status"]] += 1
        contract = {
            "id": key, "split": split, "pdf": pdfs[key]["path"],
            "txt": texts[key]["path"] if key in texts else None,
        }
        contracts.append(contract)
        rows_out.append({**contract, "fields": fields})
    manifest = {
        "sources": SOURCES, "benchmark_sha256": digest,
        "counts": {"development": len(dev), "test": len(test), "pdf": len(pdfs), "txt": len(texts)},
        "field_counts": counts,
        "contracts": contracts,
    }
    for split in counts:
        write_json(folder / f"{split}_references.json",
                   [row for row in rows_out if row["split"] == split])
    write_json(manifest_path, manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/cuad"))
    parser.add_argument("--manifest", type=Path, default=Path("evaluation/cuad_split.json"))
    parser.add_argument("--fetch", action="store_true", help="Download missing pinned inputs")
    args = parser.parse_args()
    if args.fetch:
        fetch_missing(args.data_dir)
    manifest = prepare(args.data_dir, args.manifest)
    print(json.dumps(manifest["counts"], sort_keys=True))


if __name__ == "__main__":
    main()
