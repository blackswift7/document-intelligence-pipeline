"""Run both PDF extraction paths on three pinned CUAD development contracts."""

import argparse
import hashlib
import json
import platform
import re
import subprocess
from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from time import perf_counter
from urllib.parse import quote
from urllib.request import urlopen

from document_intelligence.pdf_extraction import extract_pdf
from document_intelligence.prepare_cuad import HF_REPO, HF_REVISION, HF_ROOT, write_json

MAX_PAGES = 2
DPI = 300


def sample_contracts(manifest: dict) -> list[dict]:
    """Pick the lowest contract ID from each of the three CUAD source parts."""
    parts = {}
    for contract in sorted(manifest["contracts"], key=lambda item: item["id"]):
        if contract["split"] == "development":
            part = PurePosixPath(contract["pdf"]).parts[2]
            parts.setdefault(part, contract)
    expected = ("Part_I", "Part_II", "Part_III")
    if not all(part in parts for part in expected):
        raise ValueError("Manifest does not cover all three CUAD development source parts")
    return [parts[part] for part in expected]


def token_agreement(native: str, ocr: str) -> float | None:
    """Measure multiset token agreement without using either method as truth."""
    left = Counter(re.findall(r"\w+", native.casefold()))
    right = Counter(re.findall(r"\w+", ocr.casefold()))
    total = sum(left.values()) + sum(right.values())
    return round(2 * sum((left & right).values()) / total, 4) if total else None


def tool_version(command: list[str]) -> str:
    result = subprocess.run(command, capture_output=True, text=True, timeout=10, check=True)
    return (result.stdout or result.stderr).splitlines()[0]


def run_sample(manifest: dict, data_dir: Path) -> dict:
    data_dir.mkdir(parents=True, exist_ok=True)
    documents = []
    for position, contract in enumerate(sample_contracts(manifest), start=1):
        asset = quote(contract["pdf"], safe="/")
        url = f"{HF_ROOT}/{HF_REPO}/resolve/{HF_REVISION}/{asset}"
        pdf = data_dir / f"contract-{position}.pdf"
        with urlopen(url, timeout=60) as response:
            content = response.read(32 * 1024 * 1024 + 1)
        if not content.startswith(b"%PDF-") or len(content) > 32 * 1024 * 1024:
            raise ValueError(f"Expected a PDF of at most 32 MiB: {contract['id']}")
        pdf.write_bytes(content)

        outputs, metrics = {}, {}
        for method in ("native", "ocr"):
            start = perf_counter()
            pages = extract_pdf(pdf, method, max_pages=MAX_PAGES, dpi=DPI)
            metrics[method] = {
                "seconds": round(perf_counter() - start, 3),
                "pages_with_text": sum(bool(page.text) for page in pages),
            }
            outputs[method] = pages
            write_json(data_dir / f"contract-{position}-{method}.json", [asdict(page) for page in pages])
        documents.append({
            "id": contract["id"],
            "source": contract["pdf"],
            "pdf_sha256": hashlib.sha256(content).hexdigest(),
            "pages": [
                {"page": native.page, "native_characters": len(native.text),
                 "ocr_characters": len(ocr.text), "token_agreement": token_agreement(native.text, ocr.text)}
                for native, ocr in zip(outputs["native"], outputs["ocr"], strict=True)
            ],
            "methods": metrics,
        })
    return {
        "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "poppler": tool_version(["pdftotext", "-v"]),
        "tesseract": tool_version(["tesseract", "--version"]),
        "cuad_revision": HF_REVISION,
        "max_pages_per_contract": MAX_PAGES,
        "ocr_dpi": DPI,
        "documents": documents,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("evaluation/cuad_split.json"))
    parser.add_argument("--data-dir", type=Path, default=Path("data/cuad/pdf-smoke"))
    parser.add_argument("--report", type=Path, default=Path("artifacts/pdf_ocr_smoke.json"))
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    report = run_sample(manifest, args.data_dir)
    write_json(args.report, report)
    for document in report["documents"]:
        print(document["id"], json.dumps(document["methods"], sort_keys=True))


if __name__ == "__main__":
    main()
