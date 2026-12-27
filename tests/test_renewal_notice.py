"""Check that notice periods are told apart from term lengths and other notices."""

import unittest

from document_intelligence.pdf_extraction import ExtractedPage
from document_intelligence.renewal_notice import find_notice
from document_intelligence.validate_extraction import audit_prediction


def page(text: str, number: int = 1) -> ExtractedPage:
    return ExtractedPage(number, "native", text)


class RenewalNoticeTest(unittest.TestCase):
    def test_reads_common_wordings(self):
        cases = {
            "This Agreement will renew for successive six (6) month periods unless either party gives "
            "written notice of non-renewal at least ninety (90) days before the end of the term.": (90, "days"),
            "The term shall automatically renew for one-year terms unless one party gives the other written "
            "notice of non-renewal at least six months prior to renewal.": (6, "months"),
            "This Agreement renews automatically each year, unless either party provides a thirty-day notice "
            "of termination.": (30, "days"),
            "It will be automatically renewed unless either party shall notify the other of its intention not "
            "to renew. Such notice must be given 120 days prior to expiration.": (120, "days"),
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                clause = find_notice([page(text)])
                self.assertEqual((clause.value, clause.unit), expected)

    def test_ignores_other_notices(self):
        for text in (
            "Either party may terminate for breach with thirty (30) days written notice.",
            "This Agreement shall automatically renew for additional periods of two (2) years.",
            "The insurer shall give at least thirty (30) days prior written notice of cancellation or non-renewal.",
            "",
        ):
            with self.subTest(text=text):
                self.assertIsNone(find_notice([page(text)]))

    def test_clause_can_cross_a_page_break(self):
        clause = find_notice([
            page("Definitions. This Agreement will automatically renew for one year unless either party", 4),
            page("gives written notice at least 60 days before the term ends. Other text.", 5)])
        self.assertEqual((clause.value, clause.unit, clause.page), (60, "days", 4))
        self.assertTrue(clause.quote.startswith("This Agreement will automatically renew"))

    def test_evidence_accepts_a_clause_that_also_states_the_term_length(self):
        text = ("This Agreement will renew for one (1) year terms unless a party gives notice of "
                "non-renewal at least thirty (30) days before the term ends.")

        def status(value, unit):
            prediction = {"renewal_notice_period": {"value": value, "unit": unit}}
            return audit_prediction(prediction, [page(text)]).fields["renewal_notice_period"].status
        self.assertEqual(status(30, "days"), "verified")
        self.assertEqual(status(1, "years"), "unsupported")


if __name__ == "__main__":
    unittest.main()
