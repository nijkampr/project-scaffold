import unittest

from settlement_worker.label_batches import acks, send, store


class PriceMessagesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO shops VALUES ('leiden', 'lumo')")

    def change(self, ident, cents, starts, sku="SK-1"):
        self.conn.execute("INSERT INTO changes (id, sku, name, per, cents, starts, entered, state) VALUES (?, ?, 'oat milk', "
                          "'piece', ?, ?, '2026-01-10T10:00:00Z', 'ok')", (ident, sku, cents, starts))

    def status(self, msg, status, at="2026-01-19T22:01:00Z"):
        return acks.take(self.conn, {"msg": msg, "status": status, "at": at})

    def test_a_change_goes_to_a_shop_once(self):
        self.change("PH-1", 189, "2026-01-20T00:00:00Z")
        self.change("PH-2", 199, "2026-01-27T00:00:00Z")
        self.assertEqual(len(send.run(self.conn, "2026-01-20")), 1)
        self.assertEqual(send.run(self.conn, "2026-01-21"), [])

    def test_what_is_shown_is_on_the_tag(self):
        self.change("PH-1", 189, "2026-01-20T00:00:00Z")
        msg, = send.run(self.conn, "2026-01-20")
        self.assertTrue(self.status(msg, "shown"))
        self.assertFalse(self.status(msg, "failed"))
        self.assertEqual(self.conn.execute("SELECT cents FROM labels").fetchone()[0], 189)

    def test_a_failed_message_is_sent_once_more(self):
        self.change("PH-1", 189, "2026-01-20T00:00:00Z")
        msg, = send.run(self.conn, "2026-01-20")
        self.status(msg, "failed")
        self.assertEqual(self.conn.execute("SELECT state FROM sends").fetchone()[0], "sent")
        self.status(msg, "failed")
        self.assertEqual(self.conn.execute("SELECT state FROM sends").fetchone()[0], "failed")
        self.assertIsNone(self.conn.execute("SELECT cents FROM labels").fetchone())

    def test_the_queue_gets_the_price_that_holds(self):
        self.change("PH-1", 189, "2026-01-13T00:00:00Z")
        send.run(self.conn, "2026-01-13")
        self.conn.execute("INSERT INTO queue VALUES ('leiden', 'SK-1', 'torn off', '2026-01-19')")
        self.assertEqual(len(send.run(self.conn, "2026-01-19")), 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM queue").fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
