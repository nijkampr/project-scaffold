import io
import unittest
from unittest import mock

from settlement_worker import cli, db
from settlement_worker.banks import portal
from tests.fake_portal import FakePortal


class StatementTest(unittest.TestCase):
    def test_the_lines_of_a_day_are_printed(self):
        line = {"entry_id": "NB-1", "direction": "debit", "amount": "12.05", "remittance": "r"}
        fake = FakePortal({("noordbank", "2026-02-27"): [line]})
        out = io.StringIO()
        with mock.patch.object(portal, "request", fake):
            self.assertEqual(cli.main(["statement", "noordbank", "2026-02-27"], db.connect(), out), 0)
        self.assertIn("NB-1 debit 12.05 r", out.getvalue())
        self.assertEqual(fake.asked, [("noordbank", "2026-02-27")])
