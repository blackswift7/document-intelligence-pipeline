"""Test the demo's sample and upload boundary without a model server."""

import base64
import gzip
import re
import socket
import threading
import unittest
from contextlib import closing
from http.client import HTTPConnection
from unittest.mock import patch

from document_intelligence.demo import DemoServer, example, review_upload
from document_intelligence.pdf_extraction import ExtractedPage


class DemoTest(unittest.TestCase):
    def test_synthetic_example_shows_accepted_and_withheld_values(self):
        data = example()
        self.assertEqual(len(data["pages"]), 2)
        self.assertEqual(data["audit"]["accepted"]["document_name"], "Services Agreement")
        self.assertIsNone(data["audit"]["accepted"]["governing_law"])
        self.assertEqual(data["audit"]["fields"]["governing_law"]["status"], "unsupported")
        self.assertEqual(data["audit"]["fields"]["renewal_notice_period"]["status"], "invalid")

    def test_supplied_prediction_is_audited_and_upload_is_removed(self):
        pdf_data = b"%PDF-1.4\nexample fixture bytes"
        payload = {"name": "sample.pdf", "pdf": base64.b64encode(pdf_data).decode(),
                   "method": "ocr", "prediction": {"document_name": "SERVICES AGREEMENT"}}
        paths = []

        def extract(path, method, *, max_pages):
            paths.append(path)
            self.assertEqual(path.read_bytes(), pdf_data)
            self.assertEqual((method, max_pages), ("ocr", 12))
            return [ExtractedPage(1, method, "SERVICES AGREEMENT")]

        with patch("document_intelligence.demo.extract_pdf", side_effect=extract):
            result = review_upload(payload, 8081)
        self.assertEqual(result["audit"]["fields"]["document_name"]["evidence"]["page"], 1)
        self.assertEqual(result["origin"], "Supplied JSON")
        self.assertFalse(paths[0].exists())

    def test_native_text_reads_beyond_the_ocr_page_limit(self):
        payload = {"name": "long.pdf", "pdf": base64.b64encode(b"%PDF-1.4").decode(), "prediction": {}}
        with patch("document_intelligence.demo.extract_pdf",
                   return_value=[ExtractedPage(1, "native", "Text")]) as extract:
            review_upload(payload, 8081)
        self.assertEqual(extract.call_args.kwargs["max_pages"], 150)

    def test_invalid_upload_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Upload a PDF"):
            review_upload({"name": "false.pdf", "pdf": "bm90IGEgUERG"}, 8081)

    def test_every_page_asset_is_served_locally(self):
        with DemoServer(0, 8081) as server:
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                def get(path, encoding="identity"):
                    with closing(HTTPConnection("127.0.0.1", server.server_port, timeout=10)) as connection:
                        connection.request("GET", path, headers={"Accept-Encoding": encoding})
                        response = connection.getresponse()
                        return response.status, response.read()

                # A spare browser connection that sends nothing must not block the page.
                idle = socket.create_connection(("127.0.0.1", server.server_port))
                self.addCleanup(idle.close)
                assets = re.findall(r'(?:src|href)="([^"]+)"', get("/")[1].decode())
                self.assertIn("/bootstrap.min.css", assets)
                for asset in assets:
                    with self.subTest(asset=asset):
                        status, plain = get(asset)
                        self.assertEqual(status, 200)
                        self.assertEqual(gzip.decompress(get(asset, "gzip")[1]), plain)
            finally:
                server.shutdown()
                thread.join()
