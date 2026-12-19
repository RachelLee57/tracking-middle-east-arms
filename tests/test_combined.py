"""Small invented exports exercise overlap handling without shipping SIPRI data."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.clean_data import sections, reconcile
from src.analyze import summarize
import pandas as pd


HEADER = """Volume of transfers of major arms
Figures are in millions of SIPRI trend-indicator values (TIVs).
Supplier,2000,2001,2000-2001,Percentage,Sum total years,Percentage of total
"""


def block(name, values="0,2"):
    return HEADER + f"X,{values},2,100%,2,100%\nTotal exports to {name},{values},2,100%,2,\n\n"


class CombinedTests(unittest.TestCase):
    def read(self, *exports):
        with TemporaryDirectory() as folder:
            blocks = []
            for i, text in enumerate(exports):
                path = Path(folder) / f"{i}.csv"
                path.write_text(text)
                blocks.extend(sections(path, range(2000, 2002)))
            return reconcile(blocks)

    def test_repeat_inside_and_across_files(self):
        records, _, info = self.read(block("A"), block("A")+block("B")+HEADER+"\n"+block("B"))
        self.assertEqual(len(records), 4)
        self.assertEqual(sum(r[3] for r in records), 4)
        self.assertEqual([i["disposition"] for i in info],
                         ["included", "duplicate", "included", "empty", "duplicate"])

    def test_conflicts(self):
        for values in [",2", "1,1"]:
            with self.assertRaisesRegex(ValueError, "Conflict"):
                self.read(block("A"), block("A", values))

    def test_timelines(self):
        frame = pd.DataFrame({"year":[2000,2001,2002,2000,2001,2002],
                              "recipient":["A"]*6,"supplier":["X"]*3+["Y"]*3,
                              "tiv_millions":pd.array([1,0,None,0,9,None],dtype="Int64")})
        cfg = dict(start_year=2000,end_year=2002,period_years=2)
        annual, a = summarize(frame,cfg,"annual")
        rolling, r = summarize(frame,cfg,"rolling")
        _, f = summarize(frame,cfg)
        self.assertEqual(a.status.tolist(), ["leader","leader","missing"])
        self.assertEqual(r.total_tiv_millions.tolist(), [10,9])
        self.assertEqual(r.leading_share_pct.tolist(), [90,100])
        self.assertEqual(f.partial_period.tolist(), [False,True])
        self.assertEqual(rolling[rolling.supplier=="X"].share_pct.tolist(), [10,0])
