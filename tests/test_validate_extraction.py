"""Exercise strict types, missing values, and page support without paid services."""

import unittest

from document_intelligence.pdf_extraction import ExtractedPage
from document_intelligence.validate_extraction import audit_prediction


class EvidenceAuditTest(unittest.TestCase):
    def setUp(self):
        self.pages = [
            ExtractedPage(1, "native", "SERVICES AGREEMENT\nThis agreement is made as of May 8, 2014, "
                          "by and between Alpha Inc. and Beta LLC."),
            ExtractedPage(2, "native", "This agreement shall be governed by the laws of Nevada. "
                          "The parties agree to venue in California."),
            ExtractedPage(3, "native", "The term will renew unless a party gives 60 days written notice."),
        ]
        self.prediction = {
            "document_name": "Services Agreement", "parties": ["Alpha Inc.", "Beta LLC"],
            "agreement_date": "2014-05-08", "governing_law": "Nevada",
            "renewal_notice_period": {"value": 60, "unit": "days"},
        }

    def test_all_five_fields_link_to_source_pages(self):
        report = audit_prediction(self.prediction, self.pages)
        self.assertEqual(report.accepted, self.prediction)
        self.assertEqual([item.evidence.page for item in report.fields.values()], [1, 1, 1, 2, 3])

    def test_schema_errors_do_not_remove_the_other_fields(self):
        for period in ({"value": "60", "unit": "days"}, {"value": True, "unit": "days"},
                       {"value": -1, "unit": "days"}, {"value": 60.0, "unit": "days"},
                       {"value": 60, "unit": "fortnights"}):
            report = audit_prediction({**self.prediction, "agreement_date": "2020-02-30",
                                       "renewal_notice_period": period}, self.pages)
            self.assertEqual(report.fields["agreement_date"].status, "invalid")
            self.assertEqual(report.fields["renewal_notice_period"].status, "invalid")
            self.assertEqual(report.accepted["document_name"], "Services Agreement")

    def test_absence_and_unsupported_claims_are_distinct(self):
        report = audit_prediction({"parties": None, "governing_law": "California"}, self.pages)
        self.assertEqual(report.fields["parties"].reason, "explicit_null")
        self.assertEqual(report.fields["document_name"].reason, "absent_key")
        self.assertEqual(report.fields["governing_law"].status, "unsupported")
        self.assertIsNone(report.accepted["governing_law"])

    def test_supplied_quote_must_be_on_the_stated_page_and_support_value(self):
        quote = "governed by the laws of Nevada"
        examples = (
            ({"page": 2, "quote": quote}, "verified", None),
            ({"page": 3, "quote": quote}, "unsupported", "quote_not_on_page"),
            ({"page": 9, "quote": quote}, "unsupported", "unknown_page"),
            ({"page": 2, "quote": "Nevada"}, "unsupported", "quote_does_not_support_field"),
            ({"page": "2", "quote": quote}, "unsupported", "invalid_citation"),
        )
        for claim, status, reason in examples:
            with self.subTest(claim=claim):
                field = audit_prediction(self.prediction, self.pages, {"governing_law": claim}).fields["governing_law"]
                self.assertEqual((field.status, field.reason), (status, reason))

    def test_separate_term_and_ambiguous_notice_are_not_accepted(self):
        for clause in ("Either party may terminate with 60 days notice. This agreement renews yearly.",
                       "The term renews unless notice is provided 60 days or 90 days before expiry."):
            page = ExtractedPage(1, "native", clause)
            for value in (60, 90):
                period = {"value": value, "unit": "days"}
                field = audit_prediction({"renewal_notice_period": period}, [page]).fields["renewal_notice_period"]
                self.assertEqual(field.status, "unsupported")
            field = audit_prediction(self.prediction, [page]).fields["renewal_notice_period"]
            self.assertEqual(field.status, "unsupported")
