import json
import unittest

import pandas as pd

from transfer_analysis import extract_discussion


class DiscussionTests(unittest.TestCase):
    def extract(self, *texts):
        return extract_discussion(pd.DataFrame([
            dict(comment_id=f"c{i}", video_id="v1", text_raw=text,
                 source_url=f"https://www.youtube.com/watch?v=v1&lc=c{i}")
            for i, text in enumerate(texts)
        ]))

    def test_shirt_goal_and_bare_numbers_are_not_money(self):
        row = self.extract("Shirt 9 scored 2 goals in 30 minutes. Worth 5?").iloc[0]
        self.assertEqual(json.loads(row.amount_raw), [])
        self.assertEqual(json.loads(row.amount_values), [])
        self.assertEqual(row.comment_id, "c0")
        self.assertEqual(row.video_id, "v1")
        self.assertEqual(row.source_url, "https://www.youtube.com/watch?v=v1&lc=c0")
        self.assertEqual(row.money_context, "unclear")
        self.assertFalse(row.require_review)

    def test_decimal_thousand_million_and_billion_values(self):
        rows = self.extract("£1.25m", "€2.5 million", "$1,250.50",
                            "£2 thousand", "€0.5 billion", "$750k", "£.5m")
        self.assertEqual([json.loads(value) for value in rows.amount_values],
                         [[1250000], [2500000], [1250.5], [2000],
                          [500000000], [750000], [500000]])

    def test_wage_transfer_and_other_cost_cues_stay_distinct(self):
        rows = self.extract("Wages of £20k per week", "Bid £3m plus £20k weekly wages",
                            "The ticket costs £20", "A transfer fee of £2m")
        self.assertEqual(rows.money_context.tolist(),
                         ["wage-like", "unclear", "unclear", "transfer-like"])
        self.assertTrue(rows.require_review.all())

    def test_multiple_amounts_preserve_currency_and_order(self):
        row = self.extract("€1.5m versus $2 million; net spend £1,250,000.").iloc[0]
        self.assertEqual(json.loads(row.amount_raw),
                         ["€1.5m", "$2 million", "£1,250,000"])
        self.assertEqual(json.loads(row.amount_values), [1500000, 2000000, 1250000])
        self.assertTrue(row.require_review)

    def test_negation_remains_uninterpreted_in_original_text(self):
        text = "Don't sell him. He is not worth £5m; no contract extension."
        row = self.extract(text).iloc[0]
        self.assertEqual(row.text_raw, text)
        self.assertEqual(json.loads(row.topic_tags),
                         ["transfer preference", "fee discussion", "contract"])
        self.assertEqual(json.loads(row.topic_triggers)["transfer preference"], ["sell"])
        self.assertEqual(row.evidence_status, "lexical cues; unverified")

    def test_multiple_topics_and_comparisons_without_figures(self):
        row = self.extract("Loan spell needs more minutes, better than last start; brilliant goal.").iloc[0]
        self.assertEqual(json.loads(row.topic_tags), ["loan", "playing time", "performance"])
        self.assertEqual(json.loads(row.topic_triggers)["loan"], ["Loan"])
        self.assertEqual(json.loads(row.amount_values), [])
        self.assertTrue(row.require_review)

    def test_malformed_numbers_are_not_partially_extracted(self):
        row = self.extract("£1,23m £1.2.3m $2e6 €2millionaire £3b").iloc[0]
        self.assertEqual(json.loads(row.amount_raw), [])
        self.assertEqual(json.loads(row.amount_values), [])

    def test_empty_input_has_exportable_stable_schema(self):
        result = extract_discussion(pd.DataFrame())
        self.assertTrue(result.empty)
        self.assertEqual(result.columns.tolist(), [
            "comment_id", "video_id", "text_raw", "source_url", "topic_tags",
            "topic_triggers", "amount_raw", "amount_values", "unresolved_amount_raw", "money_context",
            "require_review", "evidence_status",
        ])
        self.assertEqual(str(result.require_review.dtype), "bool")

    def test_currency_free_range_and_unit_remain_unresolved(self):
        row = self.extract("15-20m or 22 million, perhaps 90m of playing time.").iloc[0]
        self.assertEqual(json.loads(row.unresolved_amount_raw), ["15-20m", "22 million", "90m"])
        self.assertEqual(json.loads(row.amount_values), [])
        self.assertEqual(row.money_context, "unclear")
        self.assertIn("unresolved number/unit text", row.evidence_status)
        self.assertTrue(row.require_review)

    def test_explicit_currency_is_not_duplicated_as_unresolved(self):
        row = self.extract("A fee of £20m.").iloc[0]
        self.assertEqual(json.loads(row.unresolved_amount_raw), [])
        self.assertEqual(json.loads(row.amount_values), [20000000])


if __name__ == "__main__":
    unittest.main()
