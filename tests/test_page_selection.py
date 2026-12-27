"""Check that deep clauses reach the model within the budget."""

import unittest

from document_intelligence.page_selection import select_context
from document_intelligence.pdf_extraction import ExtractedPage

FILLER = "The supplier shall deliver ordinary goods to the buyer. " * 50
LAW = "This Agreement shall be governed by and construed under the laws of the State of Nevada."
NOTICE = ("This Agreement will automatically renew for successive one year terms unless either party "
          "gives written notice of non-renewal at least sixty (60) days before the term ends.")


class PageSelectionTest(unittest.TestCase):
    def test_finds_both_deep_clauses_and_keeps_page_numbers(self):
        pages = [ExtractedPage(number, "native", FILLER) for number in range(1, 21)]
        pages[0] = ExtractedPage(1, "native", "SUPPLY AGREEMENT between Acme Inc. and Beta LLC. " + FILLER)
        pages[11] = ExtractedPage(12, "native", FILLER + NOTICE + " " + FILLER)
        pages[18] = ExtractedPage(19, "native", FILLER + LAW)
        context = select_context(pages, 6000)
        self.assertLessEqual(len(context), 6000)
        self.assertTrue(context.startswith("[Page 1]\nSUPPLY AGREEMENT"))
        self.assertIn(LAW, context)
        self.assertIn(NOTICE, context)
        self.assertLess(context.index("[Page 12]"), context.index("[Page 19]"))

    def test_short_and_empty_documents(self):
        page = ExtractedPage(1, "native", "Short agreement. " + LAW)
        self.assertEqual(select_context([page], 6000), "[Page 1]\n" + page.text)
        self.assertEqual(select_context([ExtractedPage(1, "native", "")], 6000), "")

    def test_overlapping_passages_are_not_repeated(self):
        pages = [ExtractedPage(1, "native", FILLER + LAW + " " + NOTICE)]
        self.assertEqual(select_context(pages, 6000).count(LAW), 1)

    def test_text_without_spaces_terminates(self):
        self.assertLessEqual(len(select_context([ExtractedPage(1, "native", "x" * 20000)], 6000)), 6000)


if __name__ == "__main__":
    unittest.main()
