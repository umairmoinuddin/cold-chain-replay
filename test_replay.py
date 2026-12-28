import unittest
import random
from replay import Ledger, events, assess


class Replay(unittest.TestCase):
    def test_correction(self):
        ledger = Ledger()
        for e in events()[:5]:
            ledger.ingest(e)
        self.assertEqual(len(ledger.history), 4)
        self.assertTrue(ledger.history[-1]["late"])
        self.assertEqual(
            [r["action"] for r in ledger.history[-2:]], ["request review", "monitor"]
        )

    def test_permutations(self):
        rng = random.Random(42)
        for _ in range(100):
            ledger = Ledger()
            for e in rng.sample(events(), len(events())):
                ledger.ingest(e)
            self.assertEqual(
                assess(ledger.samples["BOX-7"])["observed_hot_windows"], [[15, 25]]
            )
            self.assertEqual(
                assess(ledger.samples["BOX-8"])["missing_intervals"], [[0, 30]]
            )

    def test_conflicts(self):
        ledger = Ledger()
        ledger.ingest(events()[0])
        for bad in [
            ("a", "BOX-7", 1, 6),
            ("z", "BOX-7", 0, 7),
            ("z", "BOX-7", 1, float("nan")),
        ]:
            with self.assertRaises(ValueError):
                ledger.ingest(bad)
        self.assertEqual(len(ledger.seen), 1)

    def test_gap(self):
        self.assertEqual(assess({0: 11, 11: 12})["observed_hot_windows"], [])

    def test_boundary(self):
        self.assertEqual(assess({0: 8, 10: 9})["action"], "monitor")

    def test_unknown(self):
        self.assertIn("No readings", Ledger().brief("Z"))
