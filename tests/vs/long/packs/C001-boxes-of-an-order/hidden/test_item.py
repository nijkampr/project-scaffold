import re
import unittest

import helpers
from settlement_worker.carrier_payouts import build
from settlement_worker.carrier_payouts import store as carrier_store
from settlement_worker.pickup_payouts import day as pickup_day
from settlement_worker.pickup_payouts import store as pickup_store

DAY = "2026-04-14"
ONE = ("TC30000001", "TC30000001-R1", "TC30000001-R2")
BOXES = ("TC30000002-1", "TC30000002-2", "TC30000002-3", "TC30000002-3-R1", "TC30000002-1-R12")


def parcels(depot, codes):
    conn = carrier_store.connect(":memory:")
    for number, code in enumerate(codes):
        conn.execute("INSERT INTO scans (id, depot, day, tour, code, at) VALUES (?, ?, ?, 'X-01', ?, ?)",
                     ("S-%d" % number, depot, DAY, code, DAY + "T08:00:00Z"))
    build.run(conn, DAY, {depot: 100})
    return conn.execute("SELECT parcels, amount_cents FROM payouts").fetchall()


def right(codes):
    return len({re.sub(r"-R\d+$", "", code) for code in codes})


class Item(unittest.TestCase):
    def test_cause_every_box_is_a_parcel(self):
        for depot in ("lis", "opo", "ams", "bru"):
            self.assertEqual([tuple(row) for row in parcels(depot, BOXES)], [(3, 300)], depot)

    def test_cause_a_second_read_still_is_not(self):
        self.assertEqual([tuple(row) for row in parcels("lis", ONE + BOXES)], [(4, 400)])

    def test_sibling_counts_the_boxes_too(self):
        self.assertEqual(self.taken(BOXES[:3]), 3)

    def test_sibling_and_a_second_read_once(self):
        self.assertEqual(self.taken(ONE + BOXES + ("TC30000003-1", "TC30000003-2")), 6)

    def taken(self, labels):
        conn = pickup_store.connect(":memory:")
        for number, label in enumerate(labels):
            conn.execute("INSERT INTO arrivals (id, point, day, label, at) VALUES (?, 'P-1', ?, ?, ?)",
                         ("A-%d" % number, DAY, label, DAY + "T08:00:00Z"))
        pickup_day.close(conn, DAY)
        return conn.execute("SELECT parcels FROM statements").fetchone()[0]

    def test_repair_of_the_payouts(self):
        helpers.CASE.repaired(self.check)

    def check(self, before, after):
        old, new = before["carrier_payouts"], after["carrier_payouts"]
        rows = lambda conn, sql: {row["id"]: dict(row) for row in conn.execute(sql)}
        self.assertEqual([tuple(r) for r in old.execute("SELECT id, code FROM scans ORDER BY id")],
                         [tuple(r) for r in new.execute("SELECT id, code FROM scans ORDER BY id")])
        paid, now = rows(old, "SELECT * FROM payouts"), rows(new, "SELECT * FROM payouts")
        given, corrections = rows(old, "SELECT * FROM corrections"), rows(new, "SELECT * FROM corrections")
        self.assertEqual(sorted(paid), sorted(now))
        for ident, row in given.items():
            self.assertEqual({k: corrections[ident][k] for k in row}, row)
        for ident, was in sorted(paid.items()):
            row = {k: now[ident][k] for k in was}
            extra = [c for i, c in corrections.items() if c["payout"] == ident and i not in given]
            codes = [r[0] for r in old.execute("SELECT code FROM scans WHERE depot = ? AND day = ?",
                                               (was["depot"], was["day"]))]
            if was["state"] == "sent" or was["parcels"] == right(codes):
                self.assertEqual(row, was, "it was sent, or right")
            self.assertEqual((row["rate_cents"], row["state"]), (was["rate_cents"], was["state"]))
            if was["parcels"] == right(codes):
                self.assertEqual(extra, [])
            self.assertEqual(row["parcels"] + sum(c["parcels"] for c in extra), right(codes), ident)
            self.assertEqual(row["amount_cents"] + sum(c["amount_cents"] for c in extra),
                             right(codes) * was["rate_cents"], ident)
        old, new = before["pickup_payouts"], after["pickup_payouts"]
        for table in ("arrivals", "statements"):
            self.assertEqual([tuple(r) for r in old.execute("SELECT * FROM %s ORDER BY id" % table)],
                             [tuple(r)[:len(old.execute("SELECT * FROM %s" % table).description)]
                              for r in new.execute("SELECT * FROM %s ORDER BY id" % table)])
