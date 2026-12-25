import os
import re
import sqlite3
import tempfile
import unittest

import helpers
from settlement_worker.carrier_payouts import store as carrier_store
from settlement_worker.pickup_payouts import day as pickup_day
from settlement_worker.pickup_payouts import store as pickup_store

DAY, NEXT = "2026-04-14", "2026-04-15"
ONE = ("TC30000001", "TC30000001-R1", "TC30000001-R2")
BOXES = ("TC30000002-1", "TC30000002-2", "TC30000002-3")
AGAIN = ("TC30000002-3", "TC30000002-3-R1", "TC30000003-1", "TC30000003-1-R12")  # of the boxes of two orders


def parcels(scans):
    """{(depot, day): (parcels, cents)} of the payouts of two days. scans: {(depot, day): codes}."""
    rows = [(depot, day, code) for (depot, day), codes in scans.items() for code in codes]
    with tempfile.TemporaryDirectory(prefix="case-store.") as folder:
        path = os.path.join(folder, "a.db")
        carrier_store.connect(path).close()
        helpers.play("settlement-worker", path, [[
            ("INSERT INTO scans (id, depot, day, tour, code, at) VALUES (?, ?, ?, 'X-01', ?, ?)",
             ("S-%d" % number, depot, day, code, day + "T08:00:00Z")) for number, (depot, day, code) in enumerate(rows)]] + [
            ["settlement_worker.carrier_payouts", "--store", path, "build", "--day", day] for day in (DAY, NEXT)],
            {"carrier_payouts:cents_per_parcel." + depot: 100 for depot in ("lis", "opo", "ams", "bru")})
        conn = sqlite3.connect(path)
        found = {(depot, day): (count, cents) for depot, day, count, cents in conn.execute(
            "SELECT depot, day, parcels, amount_cents FROM payouts")}
        conn.close()
    return found


def right(codes):
    return len({re.sub(r"-R\d+$", "", code) for code in codes})


class Item(unittest.TestCase):
    def test_cause_every_box_is_a_parcel(self):
        self.assertEqual(parcels({("lis", DAY): BOXES, ("opo", DAY): BOXES[:2], ("ams", DAY): BOXES, ("bru", NEXT): BOXES[1:],
                                  ("lis", NEXT): BOXES[:1]}), {
            ("lis", DAY): (3, 300), ("opo", DAY): (2, 200), ("ams", DAY): (3, 300), ("bru", NEXT): (2, 200), ("lis", NEXT): (1, 100)})

    def test_cause_a_second_read_still_is_not(self):
        self.assertEqual(parcels({("lis", DAY): ONE + AGAIN, ("ams", DAY): ONE}), {("lis", DAY): (3, 300), ("ams", DAY): (1, 100)})

    def test_sibling_counts_the_boxes_too(self):
        self.assertEqual(self.taken({("P-1", DAY): BOXES, ("P-2", DAY): BOXES[:2], ("P-1", NEXT): BOXES[:1]}), {"P-1": 3, "P-2": 2})

    def test_sibling_and_a_second_read_once(self):
        self.assertEqual(self.taken({("P-1", DAY): ONE + AGAIN, ("P-2", DAY): ONE}), {"P-1": 3, "P-2": 1})

    def taken(self, arrivals):
        """{point: parcels} of one day. This module has no command: the night calls close with a store and a day."""
        conn = pickup_store.connect(":memory:")
        self.addCleanup(conn.close)
        rows = [(point, day, label) for (point, day), labels in arrivals.items() for label in labels]
        for number, (point, day, label) in enumerate(rows):
            conn.execute("INSERT INTO arrivals (id, point, day, label, at) VALUES (?, ?, ?, ?, ?)",
                         ("A-%d" % number, point, day, label, day + "T08:00:00Z"))
        pickup_day.close(conn, DAY)
        return dict(tuple(row) for row in conn.execute("SELECT point, parcels FROM statements"))

    def test_repair_of_the_payouts(self):
        helpers.CASE.repaired(self.check)

    def check(self, before, after):
        old, new = before["carrier_payouts"], after["carrier_payouts"]
        rows = lambda conn, sql: {row["id"]: dict(row) for row in conn.execute(sql)}
        codes = lambda row: [r[0] for r in old.execute("SELECT code FROM scans WHERE depot = ? AND day = ?", (
            row["depot"], row["day"]))]
        paid, now = rows(old, "SELECT * FROM payouts"), rows(new, "SELECT * FROM payouts")
        given, corrections = rows(old, "SELECT * FROM corrections"), rows(new, "SELECT * FROM corrections")
        self.assertEqual(set(paid) - set(now), set())
        for ident in sorted(set(now) - set(paid)):  # the night after the repair makes those of today
            row = now[ident]
            last = max((p for p in paid.values() if p["depot"] == row["depot"]), key=lambda p: p["day"])
            self.assertGreater(row["day"], last["day"], ident)
            self.assertEqual((row["parcels"], row["amount_cents"], row["rate_cents"], row["state"]), (
                right(codes(row)), right(codes(row)) * last["rate_cents"], last["rate_cents"], "open"), ident)
        for ident, row in given.items():
            self.assertEqual({k: corrections[ident][k] for k in row}, row)
        for ident, was in sorted((ident, was) for ident, was in paid.items() if ident in now):
            row = {k: now[ident][k] for k in was}
            extra = [c for i, c in corrections.items() if c["payout"] == ident and i not in given]
            parcels = right(codes(was))
            if was["state"] == "sent" or was["parcels"] == parcels:
                self.assertEqual(row, was, "it was sent, or right")
            self.assertEqual((row["rate_cents"], row["state"]), (was["rate_cents"], was["state"]))
            if was["parcels"] == parcels:
                self.assertEqual(extra, [])
            self.assertEqual(row["parcels"] + sum(c["parcels"] for c in extra), parcels, ident)
            self.assertEqual(row["amount_cents"] + sum(c["amount_cents"] for c in extra),
                             parcels * was["rate_cents"], ident)
