"""Regression tests for the CUAD release adapter."""

import unittest

from document_intelligence.cuad_fields import FIELDS, normalize, reference_fields
from document_intelligence.prepare_cuad import contract_id, index


class CuadFieldsTest(unittest.TestCase):
    def test_normalizes_five_fields(self):
        samples = {
            "document_name": ("  Service   Agreement ", "Service Agreement"),
            "parties": ("Example Inc.; Other LLC", ["Example Inc.", "Other LLC"]),
            "agreement_date": ("5/8/14", "2014-05-08"),
            "governing_law": (" Nevada ", "Nevada"),
            "renewal_notice_period": ("(6) months; 6 months", {"value": 6, "unit": "months"}),
        }
        for field, (raw, expected) in samples.items():
            with self.subTest(field=field):
                self.assertEqual(normalize(field, raw), expected)

    def test_missing_and_unsupported_references(self):
        row = dict.fromkeys(FIELDS.values(), "")
        row.update({f"{column}-Answer": "" for column in FIELDS.values()})
        row["Notice Period To Terminate Renewal- Answer"] = "60 days; 180 days"
        row["Agreement Date-Answer"] = "01/[]/2020"
        row["Agreement Date"] = "Signed January [], 2020"
        fields = reference_fields(row)
        self.assertEqual(fields["parties"]["status"], "missing")
        self.assertEqual(fields["agreement_date"]["status"], "unsupported")
        self.assertEqual(fields["agreement_date"]["evidence"], "Signed January [], 2020")
        self.assertEqual(fields["renewal_notice_period"]["status"], "unsupported")

    def test_canonical_identifiers_reject_collisions(self):
        self.assertEqual(contract_id("Contract-A.PDF"), contract_id("contract a.txt"))
        with self.assertRaises(ValueError):
            index(["Contract-A.PDF", "contract a.pdf"], str)
