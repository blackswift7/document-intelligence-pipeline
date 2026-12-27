"""Keep the English and Persian documentation in step."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PAIRS = [(ROOT / "README.md", ROOT / "README.fa.md"), (ROOT / "CHANGELOG.md", ROOT / "CHANGELOG.fa.md"),
         (DOCS / "report.md", DOCS / "report_fa.md")]
PAIRS += [(page, DOCS / "fa" / page.name) for page in sorted(DOCS.glob("*.md")) if not page.name.startswith("report")]
FENCE = re.compile(r"^(~~~|```)(\w*)\n(.*?)^\1$", re.S | re.M)
LINK = re.compile(r"\]\((?!https?:|#)([^)#]+)\)")


def commands(path: Path) -> list[str]:
    """Return code blocks, except diagrams, whose labels are translated."""
    return [body for _, language, body in FENCE.findall(path.read_text(encoding="utf-8")) if language != "mermaid"]


class DocumentationTest(unittest.TestCase):
    def test_every_page_has_both_languages_with_the_same_commands(self):
        for english, persian in PAIRS:
            with self.subTest(page=english.name):
                self.assertTrue(persian.exists())
                self.assertEqual(commands(english), commands(persian))

    def test_local_links_exist(self):
        for page in (page for pair in PAIRS for page in pair):
            for target in LINK.findall(page.read_text(encoding="utf-8")):
                with self.subTest(page=page.name, target=target):
                    self.assertTrue((page.parent / target).exists())


if __name__ == "__main__":
    unittest.main()
