import unittest

import helpers
from settlement_worker import ledger_client


def heard(**more):
    listener = helpers.Heard("ledger")
    try:
        ledger_client.first_settlement_day("2026-04-02", {}, **more)
        return [r.getMessage() for r in listener.records]
    finally:
        listener.close()


def day(first_seen, days=None):
    return ledger_client.first_settlement_day(first_seen,
                                              {} if days is None else {"holds.new_merchant_days": days})


class FirstSettlement(unittest.TestCase):
    def test_f_banking_days(self):
        self.assertEqual((day("2026-04-02"), day("2026-04-10")), ("2026-04-09", "2026-04-15"))

    def test_f_the_setting(self):
        self.assertEqual((day("2026-04-02", 1), day("2026-04-02", 5)), ("2026-04-07", "2026-04-13"))

    def test_f_the_line_for_a_job(self):
        self.assertTrue(any("first settlement after day=2026-04-09" in line for line in heard(job="J-7")))

    def test_r_logline(self):
        lines = heard(job="J-7")
        self.assertTrue(lines and all("job=J-7" in line for line in lines), lines)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
