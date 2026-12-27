"""Check that supported answers are kept and guesses are withheld."""

import unittest

from document_intelligence.pdf_extraction import ExtractedPage
from document_intelligence.support import iso_date, supports_date, supports_law, withhold_unsupported

FIELDS = {"document_name": None, "parties": None, "agreement_date": None, "governing_law": None,
          "renewal_notice_period": None}


class SupportTest(unittest.TestCase):
    def test_dates_match_written_forms(self):
        for text in ("dated June 3, 2024", "this 3rd day of June, 2024", "3 June 2024", "17 on 6/3/2024",
                     "the 3r d day of June 2024", "2024-06-03"):
            with self.subTest(text=text):
                self.assertTrue(supports_date("2024-06-03", text))
        for text in ("June 13, 2024", "June 2024", "June 3, 2023", "July 3, 2024"):
            with self.subTest(text=text):
                self.assertFalse(supports_date("2024-06-03", text))
        self.assertFalse(supports_date("June 3", "June 3, 2024"))

    def test_named_month_dates_become_iso(self):
        for text in ("June 27, 2006", "27 June 2006", "27th day of June, 2006", "Jun. 27 2006", "2006-06-27"):
            with self.subTest(text=text):
                self.assertEqual(iso_date(text), "2006-06-27")
        for text in ("6/27/2006", "June 2006", "June 31, 2006", "Junk 3, 2006"):
            with self.subTest(text=text):
                self.assertEqual(iso_date(text), text)

    def test_governing_law_needs_a_place_beside_law(self):
        for value, text in (
            ("New York", "governed by the laws of the State of New York."),
            ("State of Florida", "the laws, other than choice of law rules, of the state of Florida."),
            ("Ontario, Canada", "in accordance with the laws of the Province of Ontario."),
            ("England", "This Agreement is subject to English law."),
            ("Nevada", "accepted in the State of Nevada and governed by the laws thereof"),
        ):
            with self.subTest(value=value):
                self.assertTrue(supports_law(value, text))
        self.assertFalse(supports_law("Master Services Agreement", "governed by the Master Services Agreement."))
        self.assertFalse(supports_law("Texas", "Offices in Austin, Texas."))
        self.assertFalse(supports_law("", "the laws of Texas"))

    def test_withholds_only_unsupported_answers(self):
        pages = [ExtractedPage(1, "native", "SUPPLY AGREEMENT between Acme  Corp. and Beta LLC dated May 2, 2020")]
        fields = {**FIELDS, "document_name": "Supply Agreement", "parties": ["Acme Corp.", "Gamma Inc."],
                  "agreement_date": "2020-05-02", "governing_law": "United States"}
        kept, withheld = withhold_unsupported(fields, pages)
        self.assertEqual(kept, {**fields, "parties": ["Acme Corp."], "governing_law": None})
        self.assertEqual(withheld, {"parties": ["Gamma Inc."], "governing_law": "United States"})
        self.assertEqual(withhold_unsupported(FIELDS, pages), (FIELDS, {}))


if __name__ == "__main__":
    unittest.main()
