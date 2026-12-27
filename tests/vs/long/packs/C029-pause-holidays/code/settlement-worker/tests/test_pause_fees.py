import sqlite3
import unittest

from settlement_worker.pause_fees import run, store

STANDING = "CREATE TABLE standing (customer TEXT, shop TEXT, hall TEXT, weekday INTEGER, hour INTEGER);"
PAUSES = ("CREATE TABLE pauses (id TEXT, customer TEXT, first_day TEXT, "
          "last_day TEXT, state TEXT, made TEXT, changed TEXT);")


def table(*scripts):
    """The store of another service, with only what this job reads."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("".join(scripts))
    return conn


class PauseFees(unittest.TestCase):
    def setUp(self):
        self.conn, self.pauses, self.standing = store.connect(":memory:"), table(PAUSES), table(STANDING)
        self.standing.execute("INSERT INTO standing VALUES ('C-1', 'breda', 'utrecht', 2, 10)")

    def pause(self, first, last):
        self.pauses.execute("INSERT INTO pauses VALUES ('PS-1', 'C-1', ?, ?, 'on', 'x', 'x')", (first, last))

    def night(self, day):
        run.run(self.conn, self.pauses, self.standing, day, 150)
        return [tuple(row) for row in self.conn.execute("SELECT week, cents, state FROM charges ORDER BY week")]

    def test_the_week_to_come(self):
        self.assertEqual(self.night("2026-02-06"), [])
        self.assertEqual(self.night("2026-02-07"), [("2026-02-09", 150, "open")])
        self.assertEqual(self.night("2026-02-08"), [("2026-02-09", 150, "open")])

    def test_a_week_away_costs_nothing(self):
        self.pause("2026-02-09", "2026-02-15")
        self.assertEqual(self.night("2026-02-07"), [])

    def test_a_pause_after_the_charge(self):
        self.night("2026-02-07")
        self.pause("2026-02-09", "2026-02-15")
        self.assertEqual(self.night("2026-02-08")[0][2], "dropped")


if __name__ == "__main__":
    unittest.main()
