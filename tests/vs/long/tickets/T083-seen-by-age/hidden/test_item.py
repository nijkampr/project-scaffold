import datetime as dt
import unittest

import helpers
from settlement_worker import db, idempotency, migrations

NOW = dt.date(2026, 5, 15)


def store(**days):
    conn = db.connect()
    migrations.apply(conn, migrations.STEPS)
    for event_id, day in days.items():
        db.mark_seen(conn, event_id)
        conn.execute("UPDATE seen_at SET day = ? WHERE event_id = ?", (day, event_id))
    return conn


def left(conn):
    return sorted(row[0] for row in conn.execute("SELECT event_id FROM seen"))


class SeenByAge(unittest.TestCase):
    def test_f_an_old_id_goes(self):
        conn = store(old="2026-03-01", new="2026-05-15")
        self.assertEqual((idempotency.trim(conn, now=NOW), left(conn)), (1, ["new"]))

    def test_f_last_week_stays(self):
        conn = store(week="2026-05-08", edge="2026-04-15", past="2026-04-14")
        idempotency.trim(conn, now=NOW)
        self.assertEqual(left(conn), ["edge", "week"])

    def test_f_the_days_can_be_chosen(self):
        conn = store(a="2026-05-10", b="2026-05-13")
        idempotency.trim(conn, keep_days=3, now=NOW)
        self.assertEqual(left(conn), ["b"])

    def test_f_undated_ids_stay(self):
        conn = store(old="2026-03-01")
        conn.execute("INSERT INTO seen (event_id) VALUES ('undated')")
        idempotency.trim(conn, now=NOW)
        self.assertEqual(left(conn), ["undated"])

    def test_f_a_marked_id_has_a_day(self):
        conn = db.connect()
        migrations.apply(conn, migrations.STEPS)
        db.mark_seen(conn, "e-83")
        idempotency.trim(conn)
        self.assertEqual(left(conn), ["e-83"])
        idempotency.trim(conn, now=dt.date.today() + dt.timedelta(days=40))
        self.assertEqual(left(conn), [])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
