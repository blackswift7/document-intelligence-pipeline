"""Verify the installed CLI entry point."""

import subprocess
import sys
import unittest
from importlib.metadata import version
from pathlib import Path


class CliTest(unittest.TestCase):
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
