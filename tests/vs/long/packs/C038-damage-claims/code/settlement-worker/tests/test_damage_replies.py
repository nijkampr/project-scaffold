import unittest

from settlement_worker.damage_replies import intake, store


class Replies(unittest.TestCase):
    def test_a_note_is_taken_once(self):
        conn = store.connect(":memory:")
        note = {"credit": "CN-1", "claim": "DC-1", "carrier": "brandts", "cents": 150, "day": "2026-01-22", "via": "desk",
                "reason": "packed badly"}
        self.assertEqual(intake.take(conn, note), "CN-1")
        self.assertIsNone(intake.take(conn, note))


if __name__ == "__main__":
    unittest.main()
