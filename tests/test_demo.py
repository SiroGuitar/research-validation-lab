import sqlite3
import unittest
from dataclasses import replace

from demo import Decision, Ledger, demo, gate, trailing_mean


class ResearchValidationTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.ledger = Ledger(self.db)
        self.item = Decision("a", "2026-01-02T10:00:00+00:00", "2026-01-02T09:59:00+00:00", 12)

    def test_appending_or_replacing_future_preserves_prefix(self):
        original = trailing_mean([1, 2, 3], 2)
        self.assertEqual(original, [None, None, 1.5])
        self.assertEqual(trailing_mean([1, 2, 3, 100], 2)[:3], original)
        self.assertEqual(trailing_mean([1, 2, 3, -100], 2)[:3], original)

    def test_unavailable_feature_is_rejected(self):
        item = replace(self.item, feature_available_at="2026-01-02T10:00:01+00:00")
        with self.assertRaisesRegex(ValueError, "not available"):
            self.ledger.record(item)
        self.assertEqual(self.ledger.count(), 0)

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "UTC offset"):
            self.ledger.record(replace(self.item, decided_at="2026-01-02T10:00:00"))

    def test_duplicate_is_idempotent_across_equivalent_offsets(self):
        self.assertTrue(self.ledger.record(self.item))
        same = replace(self.item, decided_at="2026-01-02T11:00:00+01:00")
        self.assertFalse(self.ledger.record(same))
        self.assertEqual(self.ledger.count(), 1)

    def test_conflicting_duplicate_is_rejected(self):
        self.ledger.record(self.item)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.ledger.record(replace(self.item, value=13))

    def test_update_and_delete_are_blocked(self):
        self.ledger.record(self.item)
        for sql in ("UPDATE decisions SET value = 7", "DELETE FROM decisions"):
            with self.subTest(sql=sql), self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(sql)
        self.assertEqual(self.ledger.count(), 1)

    def test_sample_gate_is_inclusive_and_demo_retains_failure(self):
        self.assertEqual(gate(3, 3), "minimum_met")
        self.assertEqual(demo()["sample_gate"], "insufficient_sample")
        self.assertTrue(demo()["future_feature_rejected"])


if __name__ == "__main__":
    unittest.main()
