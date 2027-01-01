"""Verify the installed command and its error messages."""

import contextlib
import io
import socket
import subprocess
import sys
import unittest
from importlib.metadata import version
from pathlib import Path
from unittest.mock import patch

from document_intelligence.llm_extraction import main
from document_intelligence.pdf_extraction import ExtractedPage


class CliTest(unittest.TestCase):
    def run_main(self, pages, *arguments) -> tuple[int, str]:
        errors = io.StringIO()
        with (patch("sys.argv", ["document-intelligence", "input.pdf", *arguments]), contextlib.redirect_stderr(errors),
              patch("document_intelligence.llm_extraction.extract_pdf", return_value=pages),
              self.assertRaises(SystemExit) as stopped):
            main()
        return stopped.exception.code, errors.getvalue()

    def test_missing_server_is_explained(self) -> None:
        with socket.socket() as unused:
            unused.bind(("127.0.0.1", 0))  # bound but not listening, so connections are refused
            code, message = self.run_main([ExtractedPage(1, "native", "Text")], "--port", str(unused.getsockname()[1]))
        self.assertEqual(code, 1)
        self.assertIn("No model server answers", message)

    def test_scan_without_text_suggests_ocr(self) -> None:
        code, message = self.run_main([ExtractedPage(1, "native", "")])
        self.assertEqual(code, 1)
        self.assertIn("choose OCR", message)

    def test_version(self) -> None:
        executable = Path(sys.executable).parent / "document-intelligence"
        if sys.platform == "win32":
            executable = executable.with_suffix(".exe")
        result = subprocess.run(
            [str(executable), "--version"],
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.stdout.strip(), version("document-intelligence-pipeline"))
