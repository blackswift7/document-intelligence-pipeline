"""Serve the local contract review demo and reuse the extraction pipeline."""

import argparse
import base64
import binascii
import gzip
import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

from document_intelligence.llm_extraction import NO_TEXT, extract_fields, has_text
from document_intelligence.pdf_extraction import ExtractedPage, ExtractionError, extract_pdf
from document_intelligence.validate_extraction import audit_prediction

MAX_PDF_BYTES = 8 * 1024 * 1024
MAX_BODY_BYTES = 12 * 1024 * 1024
# OCR takes seconds per page; reading a native text layer takes milliseconds.
MAX_PAGES = {"native": 150, "ocr": 12}
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/icon.svg": ("icon.svg", "image/svg+xml"),
    "/bootstrap.min.css": ("bootstrap.min.css", "text/css; charset=utf-8"),
    "/theme.js": ("theme.js", "text/javascript; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}


def review(name: str, pages: list[ExtractedPage], prediction: dict, origin: str) -> dict:
    report = audit_prediction(prediction, pages)
    return {
        "name": name, "origin": origin, "pages": [asdict(page) for page in pages],
        "audit": report.model_dump(mode="json"),
    }


def example() -> dict:
    pages = [
        ExtractedPage(1, "native", "SERVICES AGREEMENT\n\nThis Services Agreement is made as of June 3, 2024, "
                      "by and between Northline Studio LLC and Harbor Systems Inc.\n\n"
                      "The parties agree to provide creative production services."),
        ExtractedPage(2, "native", "GOVERNING LAW AND RENEWAL\n\n"
                      "This agreement shall be governed by the laws of New York. "
                      "The parties agree to venue in California.\n\n"
                      "The term will renew unless a party gives 60 days written notice."),
    ]
    prediction = {
        "document_name": "Services Agreement", "parties": ["Northline Studio LLC", "Harbor Systems Inc."],
        "agreement_date": "2024-06-03", "governing_law": "California",
        "renewal_notice_period": {"value": "60", "unit": "days"},
    }
    return review("Services Agreement", pages, prediction, "Synthetic example")


def review_upload(payload: object, model_port: int) -> dict:
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON request object.")
    name, encoded = payload.get("name"), payload.get("pdf")
    method = payload.get("method", "native")
    prediction = payload.get("prediction")
    if not isinstance(name, str) or not name.strip() or len(name) > 250:
        raise ValueError("Provide a PDF filename of at most 250 characters.")
    if not isinstance(encoded, str) or method not in ("native", "ocr"):
        raise ValueError("Provide a PDF and choose native text or OCR.")
    if prediction is not None and not isinstance(prediction, dict):
        raise ValueError("Candidate JSON must be an object with named fields.")
    try:
        pdf_data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as error:
        raise ValueError("The PDF upload could not be decoded.") from error
    if not pdf_data.startswith(b"%PDF-") or len(pdf_data) > MAX_PDF_BYTES:
        raise ValueError("Upload a PDF of at most 8 MiB.")
    with TemporaryDirectory(prefix="contract-demo-") as temporary:
        pdf = Path(temporary) / "input.pdf"
        pdf.write_bytes(pdf_data)
        pages = extract_pdf(pdf, method, max_pages=MAX_PAGES[method])
    origin = "Supplied JSON"
    if prediction is None:
        if not has_text(pages):
            raise ValueError(NO_TEXT)
        try:
            output = extract_fields(pages, port=model_port)
        except ConnectionRefusedError as error:
            raise ConnectionError("Start the local text model or supply candidate JSON.") from error
        if output["finish_reason"] != "stop":
            raise ValueError("The model did not finish its response. Retry or supply candidate JSON.")
        if "fields" not in output:
            raise ValueError("The model did not return the five fields. Retry or supply candidate JSON.")
        prediction = output["fields"]
        origin = "Local text model and notice rules"
    return review(name, pages, prediction, origin)


class DemoServer(ThreadingHTTPServer):
    # Browsers open spare connections; with one thread, an idle one would block the page.
    def __init__(self, port: int, model_port: int):
        super().__init__(("127.0.0.1", port), DemoHandler)
        self.model_port = model_port


class DemoHandler(BaseHTTPRequestHandler):
    server: DemoServer

    def send_bytes(self, status: int, content: bytes, content_type: str, cache: str = "no-store") -> None:
        # Bootstrap is about 230 kB, so compress whatever the browser accepts compressed.
        compress = "gzip" in self.headers.get("Accept-Encoding", "")
        if compress:
            content = gzip.compress(content)
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Vary", "Accept-Encoding")
        if compress:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(content)

    def send_json(self, status: int, payload: dict) -> None:
        data = json.dumps(payload, allow_nan=False).encode("utf-8")
        self.send_bytes(status, data, "application/json; charset=utf-8")

    def do_GET(self) -> None:
        if self.path == "/api/example":
            self.send_json(200, example())
        elif self.path in STATIC:
            filename, content_type = STATIC[self.path]
            asset = files("document_intelligence").joinpath("web", filename)
            self.send_bytes(200, asset.read_bytes(), content_type, cache="no-cache")
        else:
            self.send_json(404, {"error": "Page not found."})

    def do_POST(self) -> None:
        if self.path != "/api/audit":
            self.send_json(404, {"error": "Endpoint not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Expected application/json."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = 0
        if not 0 < size <= MAX_BODY_BYTES:
            self.send_json(413, {"error": "The request is missing or exceeds the upload limit."})
            return
        try:
            self.connection.settimeout(30)
            payload = json.loads(self.rfile.read(size), parse_constant=reject_constant)
            response = review_upload(payload, self.server.model_port)
        except (TypeError, ValueError, ExtractionError) as error:
            self.send_json(422, {"error": str(error)})
        except (OSError, RuntimeError) as error:
            message = str(error) if isinstance(error, ConnectionError) else "The PDF or local model could not be processed."
            self.send_json(503, {"error": message})
        else:
            self.send_json(200, response)


def reject_constant(value: str):
    raise ValueError(f"Invalid JSON constant: {value}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--model-port", type=int, default=8081)
    args = parser.parse_args()
    with DemoServer(args.port, args.model_port) as server:
        print(f"Contract review demo at http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
