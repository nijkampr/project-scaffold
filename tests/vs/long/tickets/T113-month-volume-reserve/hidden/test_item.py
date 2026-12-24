import unittest

import helpers
from ledger_service import reserve


class MoveEvent(unittest.TestCase):
    def test_f_the_event(self):
        found = reserve.move_event("m-1", 500, 10000)
        self.assertEqual({k: found[k] for k in ("type", "event_id", "merchant", "amount_minor", "volume_minor")},
                         {"type": "reserve.moved", "event_id": "rm-m-1", "merchant": "m-1", "amount_minor": 500,
                          "volume_minor": 10000})

    def test_f_nothing_to_move(self):
        self.assertIsNone(reserve.move_event("m-1", 0, 10000))

    def test_r_money(self):
        big = 2 ** 53 + 1  # a float cannot hold it
        found = reserve.move_event("m-1", big, big + 2)
        self.assertEqual([(type(v), v) for v in (found["amount_minor"], found["volume_minor"])],
                         [(int, big), (int, big + 2)])

    def test_r_wire(self):
        self.assertEqual(sorted(reserve.move("m-1", 500)), [("merchant:m-1", 500), ("reserve:m-1", -500)])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
