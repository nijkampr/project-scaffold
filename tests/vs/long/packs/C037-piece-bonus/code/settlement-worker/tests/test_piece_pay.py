import unittest

from settlement_worker.piece_pay import amounts, run, store

RULES = {"weights": {"dry": 2, "chilled": 3, "frozen": 4}, "norm": 1200, "cap": 600, "penalty": 25, "cents_per_point": 4}


class Amounts(unittest.TestCase):
    def test_a_piece_is_worth_more_in_the_cold(self):
        picks = [{"pieces": 10, "zone": "dry"}, {"pieces": 10, "zone": "frozen"}]
        self.assertEqual(amounts.points_of(picks, RULES), 60)

    def test_nothing_below_the_norm(self):
        self.assertEqual(amounts.cents_of(1100, 0, RULES), 0)

    def test_a_reported_piece_comes_off(self):
        self.assertEqual(amounts.cents_of(1400, 2, RULES), 600)


class Run(unittest.TestCase):
    def test_a_shift_gets_one_slip(self):
        scans, door, conn = store.connect(":memory:"), store.connect(":memory:"), store.connect(":memory:")
        scans.executescript("CREATE TABLE shifts (picker, day); CREATE TABLE picks (picker, day, pieces, zone);"
                            "INSERT INTO shifts VALUES ('PK-1', '2026-01-20');"
                            "INSERT INTO picks VALUES ('PK-1', '2026-01-20', 400, 'frozen');")
        door.executescript("CREATE TABLE errors (picker, day, pieces);")
        self.assertEqual(len(run.run(conn, scans, door, "2026-01-21", RULES)), 1)
        self.assertEqual(run.run(conn, scans, door, "2026-01-22", RULES), [])
        self.assertEqual(conn.execute("SELECT cents FROM slips").fetchone()[0], 1600)
