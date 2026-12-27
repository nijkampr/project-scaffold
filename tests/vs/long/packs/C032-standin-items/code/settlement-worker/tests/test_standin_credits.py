import unittest

from settlement_worker.standin_credits import run, store


class StandinCredits(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO debited VALUES ('SP-1', 600, 2)")

    def scan(self, msg="SD-1", reason="refused", packs=1):
        self.conn.execute("INSERT INTO refusals VALUES (?, 'SP-1', ?, ?, '2026-01-20')", (msg, packs, reason))

    def cents(self):
        run.run(self.conn, "2026-01-20")
        return [r["cents"] for r in self.conn.execute("SELECT cents FROM credits ORDER BY refusal")]

    def test_one_of_two_packs(self):
        self.scan()
        self.assertEqual(self.cents(), [300])

    def test_a_damaged_one_is_for_the_claims_desk(self):
        self.scan(reason="damaged")
        self.assertEqual(self.cents(), [])

    def test_from_the_till(self):
        self.scan()
        self.conn.execute("INSERT INTO by_hand VALUES ('SP-1', 600, 'Sanne de Wit', '2026-01-20')")
        self.assertEqual(self.cents(), [])
