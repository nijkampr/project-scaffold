import unittest

from checkout_api.piece_door import intake, store


class Door(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.conn.execute("INSERT INTO totes VALUES ('PO-1', 'PK-1', '2026-01-20')")
        self.conn.execute("INSERT INTO picks VALUES ('PO-1', 1, 'PK-1', '2026-01-20', 6)")

    def send(self, msg="DE-1", order="PO-1", line=1):
        intake.take(self.conn, {"msg": msg, "order": order, "line": line, "kind": "wrong", "pieces": 2,
                                "at": "2026-01-20T17:00:00Z"})

    def rows(self):
        return [tuple(row) for row in self.conn.execute("SELECT id, picker, day FROM errors")]

    def test_a_mistake_is_charged_to_the_picker(self):
        self.send()
        self.assertEqual(self.rows(), [("DE-1", "PK-1", "2026-01-20")])

    def test_a_report_that_comes_again_is_taken_once(self):
        self.send()
        self.send()
        self.assertEqual(len(self.rows()), 1)

    def test_an_order_nobody_picked_is_left_out(self):
        self.send(order="PO-9")
        self.assertEqual(self.rows(), [])
