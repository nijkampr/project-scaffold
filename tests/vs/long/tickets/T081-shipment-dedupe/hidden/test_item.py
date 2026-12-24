import importlib
import json
import os
import tempfile
import unittest

import helpers
from checkout_api import migrations, orders
from checkout_api.events import intake

STRICT = {"events.strict_parsing": True}


def store(path=":memory:"):
    conn = orders.connect(path)
    migrations.apply(conn, migrations.STEPS)
    return conn


def shipment(event_id, job="J-81"):
    return json.dumps({"type": "shipment.updated", "event_id": event_id, "job": job, "carrier": "snelvoet"})


def settled(event_id):
    return json.dumps({"type": "settlement.completed", "event_id": event_id, "job": "J-81",
                       "settled_at": "2026-05-15T08:00:00Z"})


class ShipmentDedupe(unittest.TestCase):
    def test_f_a_copy_is_a_duplicate(self):
        conn = store()
        got = [intake.handle(conn, shipment(x), STRICT) for x in ("s-1", "s-1", "s-2")]
        self.assertEqual(got, ["done", "duplicate", "done"])

    def test_f_a_restart_does_not_forget(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "orders.db")
            got = []
            for _ in range(2):
                importlib.reload(intake)  # as a host that was started again
                conn = store(path)
                got.append(intake.handle(conn, shipment("s-restart"), STRICT))
                conn.commit()
                conn.close()
        self.assertEqual(got, ["done", "duplicate"])

    def test_f_other_events_as_before(self):
        conn = store()
        orders.create(conn, "o1", "pay_1", "J-81", 900, "corner-shop")
        self.assertEqual([intake.handle(conn, settled("x-1"), STRICT) for _ in range(2)], ["done", "done"])
        self.assertEqual(orders.status_of(conn, "o1"), "paid")

    def test_r_wire(self):
        conn = store()
        orders.create(conn, "o1", "pay_1", "J-81", 900, "corner-shop")
        refund = json.dumps({"type": "refund.completed", "event_id": "r-1", "job": "J-81",
                             "refunded_at": "2026-05-15T09:00:00Z"})
        got = [intake.handle(conn, raw, STRICT) for raw in (settled("w-1"), shipment("w-2"), refund)]
        self.assertEqual(got, ["done", "done", "done"])
        self.assertEqual(orders.status_of(conn, "o1"), "refunded")

    def test_r_keep(self):
        conn = store()
        orders.create(conn, "o1", "pay_1", "J-81", 900, "corner-shop")
        intake.handle(conn, "{", STRICT)
        for _ in range(2):
            intake.handle(conn, shipment("k-1"), STRICT)
        self.assertEqual(orders.status_of(conn, "o1"), "new")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM dead_letter").fetchone()[0], 1)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
