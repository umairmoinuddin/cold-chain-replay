import json
import sqlite3
import unittest
from replay import events, Ledger, assess
from study import play, experiment, render, ROOT


class Study(unittest.TestCase):
    def test_exhaustive(self):
        counts = experiment()
        self.assertEqual(counts, json.loads((ROOT / "study.json").read_text()))
        self.assertEqual(counts["orders"], 5040)
        self.assertEqual(counts["replay_window"], 5040)
        self.assertEqual(counts["baseline_window"], 486)

    def test_counterexample(self):
        steps = play(events())
        self.assertEqual([x["revision"] for x in steps[:5]], [1, 2, 3, 3, 4])
        self.assertEqual(steps[4]["baseline"]["action"], "request review")
        self.assertEqual(steps[4]["replay"]["action"], "monitor")
        self.assertEqual(steps[6]["baseline"]["observed_hot_windows"], [[5, 25]])
        self.assertEqual(steps[6]["replay"]["observed_hot_windows"], [[15, 25]])

    def test_sql(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        sql = (ROOT / "reconcile.sql").read_text()
        self.assertEqual(
            db.execute(sql).fetchall(),
            [
                ("BOX-7", "observed_window", 15, 25),
                ("BOX-8", "missing_interval", 0, 30),
            ],
        )
        self.assertCountEqual(
            [
                list(r)
                for r in db.execute(
                    sql.split("), samples AS")[0] + ") SELECT * FROM arrivals"
                )
            ],
            events(),
        )

    def test_viewer(self):
        self.assertEqual(render(), (ROOT / "walkthrough.html").read_text())

    def test_exact_boundaries(self):
        self.assertEqual(assess({0: 9, 10: 9})["observed_hot_windows"], [[0, 10]])
        self.assertEqual(assess({0: 9, 5: 8, 10: 9})["observed_hot_windows"], [])
        self.assertEqual(assess({0: 9, 11: 9})["missing_intervals"], [[0, 11]])

    def test_gap_filled(self):
        ledger = Ledger()
        for row in [["a", "X", 0, 5], ["b", "X", 20, 6], ["c", "X", 10, 5]]:
            ledger.ingest(row)
        self.assertEqual(
            [r["action"] for r in ledger.history],
            ["monitor", "request review", "monitor"],
        )
