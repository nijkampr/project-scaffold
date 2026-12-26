import unittest

from checkout_api.recall_intake import store, take


class IntakeTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def message(self, supplier="veenstra", number="Q-1", lots="L1,L2", revision=1):
        self.conn.execute("INSERT INTO inbox (supplier, number, revision, article, lots, at) VALUES (?, ?, ?, 'A-101', ?, "
                          "'2026-01-20T14:00:00Z')", (supplier, number, revision, lots))

    def lots(self):
        return [tuple(r) for r in self.conn.execute("SELECT supplier, lot FROM lots ORDER BY supplier, lot")]

    def test_a_message_becomes_a_recall_with_its_lots(self):
        self.message()
        self.assertEqual(take.run(self.conn, "2026-01-21"), 2)
        self.assertEqual(self.lots(), [("veenstra", "L1"), ("veenstra", "L2")])
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM inbox").fetchone()[0], 0)

    def test_two_suppliers_with_the_same_number(self):
        self.message(lots="L1")
        self.message(supplier="zuivelhof", lots="L1")
        self.assertEqual(take.run(self.conn, "2026-01-21"), 2)

    def test_what_comes_today_waits_for_tonight(self):
        self.message()
        self.assertEqual(take.run(self.conn, "2026-01-20"), 0)


if __name__ == "__main__":
    unittest.main()
