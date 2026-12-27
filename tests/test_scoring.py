"""Check that scoring forgives label formatting but not wrong answers."""

import unittest

from document_intelligence.scoring import field_counts, is_scorable, party_names, party_overlap, same_value


class ScoringTest(unittest.TestCase):
    def test_role_text_does_not_hide_a_correct_party_list(self):
        cases = [
            ['I-ESCROW, INC. ("i-Escrow" )', '2THEMART.COM, INC. ("2TheMart")'],
            ['I-Escrow, Inc. (the “Company”)', '2TheMart.com, Inc. ("2TheMart")("Party" and collectively the "Parties")'],
            ['I-Escrow, Inc. ("Escrow")', '2TheMart.com, Inc. ("Mart")', 'Escrow and Mart (each a "Party")'],
            ['I-Escrow, Inc. ("Escrow"', ' collectively with Mart, "Group")', '2TheMart.com, Inc.'],
            ['(I-Escrow, Inc. ("Escrow")', '2TheMart.com, Inc. ("Mart"))'],
        ]
        for reference in cases:
            with self.subTest(reference=reference):
                self.assertTrue(same_value("parties", ["2TheMart.com, Inc.", "i-Escrow, Inc."], reference))

    def test_different_parties_still_fail(self):
        reference = ['Acme Inc. ("Company")', 'Beta LLC ("Buyer")']
        for wrong in (["Acme Inc."], ["Acme Inc.", "Gamma LLC"], ["Acme Inc.", "Beta LLC", "Gamma LLC"],
                      ["Company", "Buyer"], ["Acme Ltd.", "Beta LLC"]):
            with self.subTest(wrong=wrong):
                self.assertFalse(same_value("parties", wrong, reference))

    def test_parentheses_and_joins_inside_names_are_kept(self):
        self.assertEqual(party_names(["Rise (Tianjin) Education Co., Ltd.", "Smith & Jones, Inc."]),
                         {"rise tianjin education co ltd", "smith and jones inc"})
        self.assertEqual(party_names(["Physician Sales and Service, Inc.", "John Doe (\"Executive\")"]),
                         {"physician sales and service inc", "john doe"})

    def test_governing_law_ignores_the_state_prefix_only(self):
        self.assertTrue(same_value("governing_law", "the laws of the State of New York", "New York"))
        self.assertTrue(same_value("governing_law", "England and Wales", "England; Wales"))
        self.assertTrue(same_value("governing_law", "State of Texas, United States of America", "Texas"))
        self.assertFalse(same_value("governing_law", "United States", "Texas"))
        self.assertTrue(same_value("governing_law", "the United States", "United States"))
        self.assertFalse(same_value("governing_law", "New Jersey", "New York"))
        self.assertFalse(same_value("governing_law", "New York", "New York; Delaware"))

    def test_missing_invalid_and_wrong_answers(self):
        present = {"status": "present", "value": "New York"}
        missing = {"status": "missing", "value": None}

        def triple(predicted, valid, reference):
            counts = field_counts("governing_law", predicted, valid, reference)
            return counts["exact"], counts["tp"], counts["fp"], counts["fn"]
        self.assertEqual(triple("New York", True, present), (1, 1, 0, 0))
        self.assertEqual(triple("Texas", True, present), (0, 0, 1, 1))
        self.assertEqual(triple(None, True, present), (0, 0, 0, 1))
        self.assertEqual(triple("Texas", True, missing), (0, 0, 1, 0))
        self.assertEqual(triple(None, True, missing), (1, 0, 0, 0))
        self.assertEqual(triple(None, False, missing), (0, 0, 0, 0))
        self.assertEqual(triple("...", True, missing), (0, 0, 1, 0))

    def test_redacted_labels_are_excluded_and_partial_lists_counted(self):
        self.assertFalse(is_scorable("parties", {"status": "present", "value": ['[] ("Franchisee")']}))
        reference = {"status": "present", "value": ["Acme Inc.", "Beta LLC"]}
        self.assertEqual(party_overlap(["Acme Inc", "Gamma"], True, reference), {"tp": 1, "fp": 1, "fn": 1})


if __name__ == "__main__":
    unittest.main()
