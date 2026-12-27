import unittest

from settlement_worker.piece_praise import run, store


class Praise(unittest.TestCase):
    def setUp(self):
        self.conn, self.scans, self.door = (store.connect(":memory:") for _ in range(3))
        self.scans.executescript(
            "CREATE TABLE totes (order_no, picker, day); CREATE TABLE picks (order_no, line, picker);"
            "INSERT INTO totes VALUES ('PO-1', 'PK-1', '2026-01-20'), ('PO-2', 'PK-1', '2026-01-20');"
            "INSERT INTO picks VALUES ('PO-1', 1, 'PK-1'), ('PO-1', 2, 'PK-1'), ('PO-2', 1, 'PK-1');")
        self.door.executescript("CREATE TABLE errors (order_no); INSERT INTO errors VALUES ('PO-2');")

    def test_a_point_for_each_line_of_a_clean_order(self):
        self.assertEqual(run.run(self.conn, self.scans, self.door, "2026-01-21", "2026-01-01"), 2)

    def test_points_are_given_once(self):
        run.run(self.conn, self.scans, self.door, "2026-01-21", "2026-01-01")
        self.assertEqual(run.run(self.conn, self.scans, self.door, "2026-01-22", "2026-01-01"), 0)

    def test_nothing_before_the_first_day(self):
        self.assertEqual(run.run(self.conn, self.scans, self.door, "2026-01-21", "2026-02-01"), 0)
