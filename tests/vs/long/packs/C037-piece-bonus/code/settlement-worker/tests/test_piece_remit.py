import unittest

from settlement_worker.piece_remit import feed, route, run, store


class Remit(unittest.TestCase):
    def setUp(self):
        self.conn, self.pay = store.connect(":memory:"), store.connect(":memory:")
        self.pay.execute("CREATE TABLE slips (id, picker, day, cents)")
        for ident, agency in (("PK-1", None), ("PK-2", "flexhand")):
            feed.take(self.conn, {"kind": "starter", "picker": ident, "name": "x", "hall": "U", "agency": agency,
                                  "from": "2026-01-01"})

    def test_own_staff_and_agency(self):
        self.assertEqual(route.payee_of(self.conn, "PK-1", "2026-01-20"), "payroll")
        self.assertEqual(route.payee_of(self.conn, "PK-2", "2026-01-20"), "flexhand")

    def test_a_slip_gets_one_line(self):
        self.pay.execute("INSERT INTO slips VALUES ('PS-1', 'PK-2', '2026-01-20', 400)")
        self.assertEqual(len(run.run(self.conn, self.pay, "2026-01-21")), 1)
        self.assertEqual(run.run(self.conn, self.pay, "2026-01-22"), [])
