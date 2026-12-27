import unittest

from settlement_worker.park_zones import charge, store


class ZonesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.executemany("INSERT INTO vans VALUES (?, ?)", [("VA-101-K", "veldhof"), ("PO-201-K", "")])

    def passed(self, plate, driven_by):
        self.conn.execute("INSERT INTO passes VALUES ('PS-1', ?, 'breda', '2026-01-27', 650, ?)", (plate, driven_by))
        charge.run(self.conn, "2026-01-28")
        return self.conn.execute("SELECT carrier FROM charges").fetchone()[0]

    def test_a_carriers_van(self):
        self.assertEqual(self.passed("VA-101-K", "veldhof"), "veldhof")

    def test_a_van_of_the_pool(self):
        self.assertEqual(self.passed("PO-201-K", "brandts"), "brandts")

    def test_a_van_nobody_drove(self):
        self.assertEqual(self.passed("PO-201-K", ""), "company")


if __name__ == "__main__":
    unittest.main()
