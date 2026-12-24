"""Exercise native extraction and OCR against small controlled PDFs."""

import shutil
import tempfile
import unittest
import zlib
from pathlib import Path

from document_intelligence.pdf_extraction import extract_pdf, run_tool

PHRASE = "CONTRACT REVIEW TEST"


def stream(payload: bytes, attributes: bytes = b"") -> bytes:
    return (b"<< /Length %d " % len(payload) + attributes + b" >>\nstream\n"
            + payload + b"\nendstream")


def write_pdf(path: Path, objects: list[bytes]) -> None:
    content = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(content))
        content.extend(b"%d 0 obj\n" % number + body + b"\nendobj\n")
    xref = len(content)
    content.extend(b"xref\n0 %d\n0000000000 65535 f \n" % (1 + len(offsets)))
    for offset in offsets:
        content.extend(b"%010d 00000 n \n" % offset)
    content.extend(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (1 + len(offsets), xref))
    path.write_bytes(content)


def text_fixture(path: Path) -> None:
    write_pdf(path, [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 2 /Kids [3 0 R 4 0 R] >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 360 160] /Resources << /Font << /F1 6 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 360 160] >>",
        stream(f"BT /F1 20 Tf 36 85 Td ({PHRASE}) Tj ET".encode("ascii")),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ])


def image_fixture(source: Path, destination: Path) -> None:
    rendered = run_tool([
        "pdftoppm", "-f", "1", "-l", "1", "-singlefile", "-r", "144", "-gray", str(source),
    ])
    magic, dimensions, max_value, pixels = rendered.split(b"\n", 3)
    width, height = map(int, dimensions.split())
    if magic != b"P5" or max_value != b"255" or len(pixels) != width * height:
        raise ValueError("Expected an 8-bit grayscale PGM fixture")
    write_pdf(destination, [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 360 160] /Resources << /XObject << /Im1 5 0 R >> >> /Contents 4 0 R >>",
        stream(b"q 360 0 0 160 0 0 cm /Im1 Do Q"),
        stream(zlib.compress(pixels),
               b"/Type /XObject /Subtype /Image /Width %d /Height %d " % (width, height)
               + b"/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode"),
    ])


@unittest.skipUnless(all(shutil.which(tool) for tool in ("pdfinfo", "pdftotext")), "Poppler required")
class PdfExtractionTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        self.source = self.folder / "contract with spaces.pdf"
        text_fixture(self.source)

    def test_native_preserves_blank_page_and_page_limit(self):
        pages = extract_pdf(self.source, "native")
        self.assertEqual([(page.page, page.text) for page in pages], [(1, PHRASE), (2, "")])
        self.assertEqual(extract_pdf(self.source, "native", max_pages=1), pages[:1])

    @unittest.skipUnless(all(shutil.which(tool) for tool in ("pdftoppm", "tesseract")), "OCR tools required")
    def test_ocr_recovers_text_from_image_only_pdf(self):
        image_pdf = self.folder / "scan.pdf"
        image_fixture(self.source, image_pdf)
        self.assertEqual(extract_pdf(image_pdf, "native")[0].text, "")
        self.assertIn(PHRASE, extract_pdf(image_pdf, "ocr")[0].text)
        self.assertEqual(extract_pdf(self.source, "ocr")[1].text, "")
