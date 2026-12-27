import unittest

from checkout_api.pause_requests import run, store


class PauseRequests(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")

    def send(self, kind, from_day=None, until=None):
        self.conn.execute("INSERT INTO inbox (kind, pause, customer, from_day, until, by, app, at) VALUES "
                          "(?, 'PS-1', 'C-1', ?, ?, 'app', '2.6', '2026-02-02T10:00:00Z')", (kind, from_day, until))
        run.run(self.conn, "2026-02-03")

    def one(self):
        return tuple(self.conn.execute("SELECT first_day, last_day, state FROM pauses").fetchone())

    def test_a_pause(self):
        self.send("pause", "2026-02-09", "2026-02-15")
        self.assertEqual(self.one(), ("2026-02-09", "2026-02-15", "on"))

    def test_back_early(self):
        self.send("pause", "2026-02-09", "2026-02-22")
        self.send("end", "2026-02-16")
        self.assertEqual(self.one(), ("2026-02-09", "2026-02-15", "on"))


if __name__ == "__main__":
    unittest.main()
