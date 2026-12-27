import sqlite3
import unittest

from settlement_worker.pause_hours import run, store

STANDING = "CREATE TABLE standing (customer TEXT, shop TEXT, hall TEXT, weekday INTEGER, hour INTEGER);"
PAUSES = ("CREATE TABLE pauses (id TEXT, customer TEXT, first_day TEXT, "
          "last_day TEXT, state TEXT, made TEXT, changed TEXT);")


def table(*scripts):
    """The store of another service, with only what this job reads."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript("".join(scripts))
    return conn


class PauseHours(unittest.TestCase):
    def setUp(self):
        self.conn, self.pauses, self.standing = store.connect(":memory:"), table(PAUSES), table(STANDING)
        self.standing.execute("INSERT INTO standing VALUES ('C-1', 'breda', 'utrecht', 2, 10)")

    def states(self):
        return [row[0] for row in self.conn.execute("SELECT state FROM kept ORDER BY day")]

    def test_a_pause_and_its_end(self):
        run.run(self.conn, self.pauses, self.standing, "2026-02-02")
        self.assertEqual(self.states(), ["held", "held"])
        self.pauses.execute("INSERT INTO pauses VALUES ('PS-1', 'C-1', '2026-02-04', '2026-02-10', 'on', 'x', 'a')")
        run.run(self.conn, self.pauses, self.standing, "2026-02-03")
        self.assertEqual(self.states(), ["free", "held"])
        self.pauses.execute("UPDATE pauses SET state = 'off', changed = 'b'")
        run.run(self.conn, self.pauses, self.standing, "2026-02-04")
        self.assertEqual(self.states()[:2], ["held", "held"])


if __name__ == "__main__":
    unittest.main()
