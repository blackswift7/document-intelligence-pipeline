"""Extract PDF text by page with Poppler or English Tesseract OCR."""

import argparse
import json
import os
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

Method = Literal["native", "ocr"]


class ExtractionError(RuntimeError):
    """An external PDF or OCR tool could not complete its work."""


@dataclass(frozen=True)
class ExtractedPage:
    page: int
    method: Method
    text: str


def run_tool(command: list[str], payload: bytes | None = None) -> bytes:
    environment = {**os.environ, "LC_ALL": "C", "OMP_THREAD_LIMIT": "1"}
    try:
        result = subprocess.run(
            command, input=payload, capture_output=True, check=True,
            timeout=60, env=environment,
        )
    except FileNotFoundError as error:
        raise ExtractionError(f"Missing executable: {command[0]}") from error
    except subprocess.TimeoutExpired as error:
        raise ExtractionError(f"{command[0]} exceeded 60 seconds") from error
    except subprocess.CalledProcessError as error:
        details = error.stderr.decode("utf-8", errors="replace").strip()
        raise ExtractionError(f"{command[0]} exited with {error.returncode}: {details}") from error
    return result.stdout


def extract_pdf(
    pdf: Path,
    method: Method,
    *,
    max_pages: int | None = None,
    dpi: int = 300,
) -> list[ExtractedPage]:
    """Read the selected prefix of a PDF, retaining empty pages and 1-based positions."""
    if method not in ("native", "ocr"):
        raise ValueError(f"Unknown extraction method: {method}")
    if max_pages is not None and max_pages < 1:
        raise ValueError("max_pages must be positive")
    if not 72 <= dpi <= 600:
        raise ValueError("dpi must be between 72 and 600")
    pdf = pdf.resolve(strict=True)
    metadata = run_tool(["pdfinfo", str(pdf)])
    match = re.search(rb"^Pages:\s+([0-9]+)\s*$", metadata, flags=re.MULTILINE)
    if match is None or int(match[1]) < 1:
        raise ExtractionError("pdfinfo did not report a positive page count")
    total = int(match[1])
    limit = min(total, max_pages) if max_pages is not None else total

    pages = []
    for page in range(1, limit + 1):
        select_page = ["-f", str(page), "-l", str(page)]
        if method == "native":
            output = run_tool([
                "pdftotext", *select_page, "-enc", "UTF-8", "-nopgbrk", str(pdf), "-",
            ])
        else:
            pixels = run_tool([
                "pdftoppm", *select_page, "-r", str(dpi), "-gray", "-singlefile", str(pdf),
            ])
            output = run_tool(["tesseract", "stdin", "stdout", "-l", "eng"], pixels)
        pages.append(ExtractedPage(page, method, output.decode("utf-8").strip()))
    return pages


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--method", choices=("native", "ocr"), required=True)
    parser.add_argument("--max-pages", type=int)
    parser.add_argument("--dpi", type=int, default=300)
    args = parser.parse_args()
    try:
        pages = extract_pdf(args.pdf, args.method, max_pages=args.max_pages, dpi=args.dpi)
    except (OSError, ValueError, ExtractionError) as error:
        parser.exit(1, f"Extraction failed: {error}\n")
    print(json.dumps([asdict(page) for page in pages], indent=2))


if __name__ == "__main__":
    main()
