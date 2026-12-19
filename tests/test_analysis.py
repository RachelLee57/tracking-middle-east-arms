import unittest
import pandas as pd
from src.analyze import summarize


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.config = dict(start_year=2000, end_year=2005, period_years=5)
        self.frame = pd.DataFrame({
            "recipient": ["A"]*4 + ["B", "C"],
            "supplier": ["X", "Y", "X", "Y", "X", "X"],
            "year": [2000, 2001, 2005, 2005, 2000, 2000],
            "tiv_millions": pd.array([1, 1, 3, 1, 0, None], dtype="Int64")
        })

    def test_ties_and_partial_period(self):
        _, rows = summarize(self.frame, self.config)
        a = rows[rows.recipient == "A"].set_index("period_start")
        self.assertEqual(a.loc[2000, "status"], "tie")
        self.assertEqual(a.loc[2000, "supplier_hhi"], .5)
        self.assertTrue(a.loc[2005, "partial_period"])
        self.assertEqual(a.loc[2005, "leading_share_pct"], 75)
        self.assertEqual(a.loc[2005, "supplier_hhi"], .625)

    def test_no_volume(self):
        _, rows = summarize(self.frame, self.config)
        b = rows[rows.recipient != "A"].set_index("recipient")
        self.assertEqual(b.loc["B","status"], "zero")
        self.assertEqual(b.loc["C","status"], "missing")
        self.assertTrue(b[["supplier_hhi","leading_share_pct"]].isna().all().all())

    def test_empty(self):
        shares, rows = summarize(self.frame.iloc[:0], self.config)
        self.assertTrue(shares.empty and rows.empty)
