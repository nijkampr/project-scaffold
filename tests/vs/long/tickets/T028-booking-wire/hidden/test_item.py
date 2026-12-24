import unittest

import helpers
from settlement_worker.events import outbound


def event():
    return outbound.settlement_completed("J-1", "2026-04-03T10:00:00Z", 1250)


class BookingWire(unittest.TestCase):
    def test_f_the_amount_is_a_number(self):
        found = event().get("amount_minor")
        self.assertEqual((type(found), found), (int, 1250))

    def test_r_wire(self):
        found = event()
        self.assertEqual({key: found.get(key) for key in ("type", "event_id", "job", "settled_at")},
                         {"type": "settlement.completed", "event_id": "settlement-J-1", "job": "J-1",
                          "settled_at": "2026-04-03T10:00:00Z"})

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
