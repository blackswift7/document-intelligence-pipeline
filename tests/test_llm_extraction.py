"""Test context selection and local model response parsing without inference."""

import json
import unittest

from document_intelligence.cuad_fields import FIELDS
from document_intelligence.llm_extraction import CONTEXT_CHARS, GUIDED_PROMPT, STRUCTURED_PROMPT, context_for, parse_fields
from document_intelligence.pdf_extraction import ExtractedPage


class LlmExtractionTest(unittest.TestCase):
    def test_ranked_context_preserves_opening_and_late_cue(self):
        pages = [ExtractedPage(number, "native", "Ordinary contract text. " * 150)
                 for number in range(1, 5)]
        pages.append(ExtractedPage(5, "native", "This agreement is governed by Nevada law."))
        early = context_for(pages, "opening")
        ranked = context_for(pages, "ranked")
        self.assertNotIn("Nevada", early)
        self.assertIn("[Page 1]", ranked)
        self.assertIn("[Page 5]\nThis agreement is governed by Nevada law.", ranked)
        self.assertLessEqual(len(ranked), CONTEXT_CHARS)

    def test_structured_prompt_changes_only_the_title_and_law_lines(self):
        pairs = list(zip(GUIDED_PROMPT.splitlines(), STRUCTURED_PROMPT.splitlines(), strict=True))
        changed = [new.split(":")[0] for old, new in pairs if old != new]
        self.assertEqual(changed, ["- document_name", "- governing_law"])

    def test_rejects_missing_keys_and_invalid_values(self):
        values = dict.fromkeys(FIELDS)
        self.assertEqual(parse_fields(json.dumps(values)), values)
        with self.assertRaises(ValueError):
            parse_fields("{}")
        with self.assertRaises(ValueError):
            parse_fields(json.dumps({**values, "parties": "A and B"}))
        with self.assertRaises(ValueError):
            parse_fields(json.dumps({**values, "renewal_notice_period": {"value": True, "unit": "days"}}))
