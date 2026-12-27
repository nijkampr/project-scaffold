import unittest

from settlement_worker.damage_cages import run, send, store


class Cages(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO contracts (carrier, from_day, cap_cents) VALUES ('brandts', '2026-01-01', 9000)")
        self.conn.execute("INSERT INTO cages VALUES ('CG-1', 'brandts', 7500, '2026-01-20')")

    def test_one_charge_for_a_cage(self):
        run.run(self.conn, "2026-01-21")
        self.assertEqual(run.run(self.conn, "2026-01-22"), [])

    def test_charges_go_out_once(self):
        run.run(self.conn, "2026-01-21")
        self.assertEqual((send.run(self.conn, "2026-01-26"), send.run(self.conn, "2026-02-02")), (1, 0))


if __name__ == "__main__":
    unittest.main()
