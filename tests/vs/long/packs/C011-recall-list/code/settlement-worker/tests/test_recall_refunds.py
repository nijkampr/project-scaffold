import os
import sqlite3
import tempfile
import unittest

from settlement_worker.recall_refunds import run, send, store


class RefundTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.notices = os.path.join(folder.name, "notices.db")
        source = sqlite3.connect(self.notices)  # as recall-notices has it, the columns the run reads
        source.execute("CREATE TABLE notices (id TEXT, order_no TEXT, supplier TEXT, number TEXT, article TEXT, kind TEXT, "
                       "state TEXT, made_on TEXT, sent_on TEXT, corrects TEXT)")
        source.execute("INSERT INTO notices VALUES ('RN-1', 'TP1', 'veenstra', 'Q-1', 'A-101', 'recall', 'sent', "
                       "'2026-01-21', '2026-01-21', NULL)")
        source.commit()
        source.close()
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)

    def money(self, kind, cents, article="A-101"):
        self.conn.execute("INSERT INTO money (order_no, article, kind, cents, at) VALUES ('TP1', ?, ?, ?, "
                          "'2026-01-19T10:00:00Z')", (article, kind, cents))

    def made(self):
        run.run(self.conn, "2026-01-21", self.notices)
        return [r[0] for r in self.conn.execute("SELECT cents FROM refunds")]

    def test_what_was_paid_for_that_article(self):
        self.money("receipt", 498)
        self.money("receipt", 329, article="A-117")
        self.assertEqual(self.made(), [498])

    def test_paid_at_the_till_is_settled(self):
        self.money("receipt", 498)
        self.conn.execute("INSERT INTO by_hand VALUES ('TP1', 'veenstra', 'Q-1', 498, 'Sanne de Wit', '2026-01-20')")
        self.assertEqual(self.made(), [])

    def test_the_refunds_go_to_the_bank_once(self):
        self.money("receipt", 498)
        self.made()
        self.assertEqual(send.send(self.conn, "2026-01-22"), (1, 498))
        self.assertEqual(send.send(self.conn, "2026-01-27"), (0, 0))


if __name__ == "__main__":
    unittest.main()
