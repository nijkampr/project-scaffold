import os
import tempfile
import unittest

from ledger_service.age_duty import claim, store

RATES = {"beer": 48, "wine": 88, "spirits": 1600}


class Duty(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.conn = store.connect(os.path.join(folder.name, "a.db"))
        self.addCleanup(self.conn.close)

    def back(self, ident, kind="beer", qty=6, contents=33):
        self.conn.execute("INSERT INTO returned (id, drop_id, sku, kind, qty, contents, day) VALUES (?, 'DL-1', 'A1', ?, ?, ?, "
                          "'2026-01-20')", (ident, kind, qty, contents))

    def test_the_duty_of_the_litres(self):
        self.back("RB-1")
        self.back("RB-2", "spirits", 1, 70)
        claim.run(self.conn, "2026-01-21", RATES)
        self.assertEqual([row["cents"] for row in self.conn.execute("SELECT cents FROM claims ORDER BY id")], [95, 1120])

    def test_one_claim_a_line(self):
        self.back("RB-1")
        claim.run(self.conn, "2026-01-21", RATES)
        self.assertEqual(claim.run(self.conn, "2026-01-22", RATES), [])
