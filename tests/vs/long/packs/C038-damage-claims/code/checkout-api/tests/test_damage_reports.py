import unittest

from checkout_api.damage_reports import intake, store


def message(report="DR-1", at="2026-01-20T11:05:00Z", source="door", delivered_at="2026-01-20T11:00:00Z"):
    return {"report": report, "order": "TR100001", "carrier": "brandts", "article": "A-1001", "name": "oat-drink-1l",
            "pieces": 1, "kind": "leaked", "source": source, "delivered_at": delivered_at, "at": at}


class Reports(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def test_a_report_is_taken_once(self):
        self.assertEqual(intake.take(self.conn, message()), "DR-1")
        self.assertIsNone(intake.take(self.conn, message()))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0], 1)

    def test_a_stop_with_nothing_wrong(self):
        self.assertEqual(intake.stop(self.conn, {"order": "TR100001", "carrier": "brandts"}), [])

    def test_a_report_from_the_door_is_in_time(self):
        intake.take(self.conn, message())
        self.assertEqual(self.conn.execute("SELECT in_time FROM reports").fetchone()[0], 1)


if __name__ == "__main__":
    unittest.main()
