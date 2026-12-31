import datetime as dt
import io
import json
import unittest
import urllib.parse
from unittest import mock

from settlement_worker import cli, config, db, matching, payouts, statement_settings, statements
from settlement_worker.banks import portal

TODAY = dt.date(2026, 3, 27)
YESTERDAY = "2026-03-26"


class Portal:
    """Pages of two lines that begin with the last line of the page before, as the portal pages."""

    def __init__(self):
        self.lines, self.asked, self.broken, self.limited, self.count = {}, [], set(), set(), 0

    def add(self, bank, date, amount, remittance, counterparty="WILLOW-GARDEN", direction="debit", reason=None):
        self.count += 1
        line = {"entry_id": "L-%d" % self.count, "booked_on": date, "direction": direction, "amount": amount,
                "currency": "EUR", "counterparty": counterparty, "remittance": remittance}
        if reason:
            line["return_reason"] = reason
        self.lines.setdefault((bank, date), []).append(line)
        return line["entry_id"]

    def __call__(self, url, headers, timeout):
        parts = urllib.parse.urlsplit(url)
        query = urllib.parse.parse_qs(parts.query)
        bank, date = parts.path.split("/")[3], query["date"][0]
        at = int(query.get("cursor", ["0"])[0])
        self.asked.append((bank, date))
        if (bank, date) in self.broken:
            return 503, {}, '{"error": "maintenance"}'
        if (bank, date) in self.limited:
            self.limited.discard((bank, date))
            return 429, {"Retry-After": "0"}, '{"error": "rate_limited"}'
        if dt.date.fromisoformat(date).weekday() > 4:
            return 404, {}, '{"error": "no_statement"}'
        lines = self.lines.get((bank, date), [])
        body = {"status": "preliminary" if date >= TODAY.isoformat() else "final", "entries": lines[at:at + 2],
                "next_cursor": str(at + 1) if at + 2 < len(lines) else None}
        return 200, {}, json.dumps(body)


class Base(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect()
        self.portal = Portal()
        patch = mock.patch.object(portal, "request", self.portal)
        patch.start()
        self.addCleanup(patch.stop)
        self.settings = dict(config.load(), **{"statements.banks": ["noordbank", "kadebank"]})

    def payout(self, number, bank="noordbank", merchant="willow-garden", amount=1250, run_date="2026-03-24"):
        payouts.record(self.conn, "P-%d" % number, bank, "J-%08x" % number, merchant, amount, "EUR", run_date)
        return "%016x" % number

    def status(self, number):
        return self.conn.execute("SELECT status FROM payouts WHERE payout_id = ?", ("P-%d" % number,)).fetchone()[0]

    def run_once(self):
        return statements.run(self.conn, self.settings, TODAY)


class SettingsTest(unittest.TestCase):
    def read(self, **values):
        return statement_settings.read(dict({"portal.url": "u"}, **{"statements." + k: v for k, v in values.items()}))

    def test_the_defaults(self):
        self.assertEqual(self.read()[1:], ([], 3, 10.0, []))

    def test_empty_counts_as_not_set(self):
        self.assertEqual(self.read(lookback_days="", timeout="", banks="")[1:], ([], 3, 10.0, []))

    def test_one_bank_as_a_word_and_a_timeout_with_a_unit(self):
        self.assertEqual(self.read(banks="noordbank", timeout="30s")[1:], (["noordbank"], 3, 30.0, []))

    def test_banks_that_split_apart_by_commas(self):
        self.assertEqual(self.read(split_banks="kadebank, leiebank").split_banks, ["kadebank", "leiebank"])

    def test_a_timeout_in_words_is_refused(self):
        with self.assertRaises(ValueError):
            self.read(timeout="soon")


class MatchingTest(unittest.TestCase):
    def test_amounts_without_floats(self):
        self.assertEqual([matching.minor(a) for a in ("4.35", "12", "0.5", "-1.20")], [435, 1200, 50, -120])

    def test_the_reference_as_each_bank_writes_it(self):
        for text in ("000000001a2b3c4d", "1A2B3C4D", "PAYOUT 0000 0000 1A2B 3C4D", "REF 000000001A2B3C4D",
                     "REF:00000000-1a2b3c4d", "RETURN 000000001a2b3c4d"):
            self.assertEqual(matching.reference(text), "000000001a2b3c4d", text)

    def test_lines_without_a_reference(self):
        for text in ("", "SEE MERCHANT PORTAL", "CHARGES 2026-03-25", "1a2b", None):
            self.assertIsNone(matching.reference(text), text)

    def test_a_long_name_is_cut_before_it_is_compared(self):
        self.assertEqual(matching.name_of("cooperatie-noordelijke-bakkers"), matching.name("Cooperatie Noordelijke B"))


class MatchTest(Base):
    def test_reference_and_amount(self):
        ref = self.payout(1)
        self.payout(2)
        self.portal.add("noordbank", YESTERDAY, "12.50", ref)
        self.assertEqual(self.run_once(), 1)
        self.assertEqual((self.status(1), self.status(2)), ("paid", "sent"))

    def test_a_cent_short_pays_nothing(self):
        ref = self.payout(1)
        line = self.portal.add("noordbank", YESTERDAY, "12.49", ref)
        self.run_once()
        self.assertEqual(self.status(1), "sent")
        self.assertEqual([row["entry_id"] for row, _ in statements.unmatched(self.conn)], [line])

    def test_a_line_without_a_reference_pays_nothing_and_names_what_it_could_be(self):
        self.payout(1)
        self.payout(2)
        line = self.portal.add("noordbank", YESTERDAY, "12.50", "")
        self.run_once()
        self.assertEqual((self.status(1), self.status(2)), ("sent", "sent"))
        self.assertEqual([(row["entry_id"], could) for row, could in statements.unmatched(self.conn)],
                         [(line, ["P-1", "P-2"])])

    def test_a_payout_of_another_bank_is_left(self):
        ref = self.payout(1, bank="kadebank")
        self.portal.add("noordbank", YESTERDAY, "12.50", ref)
        self.run_once()
        self.assertEqual(self.status(1), "sent")

    def test_a_return(self):
        ref = self.payout(1)
        self.portal.add("noordbank", "2026-03-25", "12.50", ref)
        self.portal.add("noordbank", YESTERDAY, "12.50", "RETURN " + ref, direction="credit", reason="AC04")
        self.run_once()
        self.run_once()
        self.assertEqual(self.status(1), "returned")


class SplitTest(Base):
    def setUp(self):
        super().setUp()
        self.settings["statements.split_banks"] = "kadebank"
        self.ref = self.payout(1, bank="kadebank")
        self.conn.execute("UPDATE payouts SET job = 'J-1a2b3c4d'")
        self.conn.execute("UPDATE payouts SET reference = '000000001a2b3c4d'")
        self.ref = "000000001a2b3c4d"

    def part(self, number, amount, date=YESTERDAY):
        return self.portal.add("kadebank", date, amount, "%s/%d" % (self.ref.lstrip("0").upper(), number))

    def test_the_parts_together_pay(self):
        self.part(1, "6.25", "2026-03-25")
        statements.run(self.conn, self.settings, dt.date(2026, 3, 25))
        self.assertEqual(self.status(1), "sent")
        self.part(2, "6.25")
        self.run_once()
        self.assertEqual(self.status(1), "paid")
        self.assertEqual(len(statements.of_payout(self.conn, "P-1")[1]), 2)

    def test_parts_that_do_not_add_up_pay_nothing(self):
        self.part(1, "6.25")
        self.part(2, "6.24")
        self.run_once()
        self.assertEqual(self.status(1), "sent")

    def test_a_bank_that_does_not_split(self):
        self.settings["statements.split_banks"] = []
        self.part(1, "6.25")
        self.part(2, "6.25")
        self.run_once()
        self.assertEqual(self.status(1), "sent")


class ForeignTest(Base):
    def debit(self, ref, instructed):
        self.portal.add("noordbank", YESTERDAY, "14.80", ref)
        self.portal.lines[("noordbank", YESTERDAY)][-1]["instructed"] = instructed

    def pounds(self):
        payouts.record(self.conn, "P-9", "noordbank", "J-00000009", "north-loom", 1250, "GBP", "2026-03-25")
        return "%016x" % 9

    def test_what_was_instructed_is_compared(self):
        self.debit(self.pounds(), {"amount": "12.50", "currency": "GBP"})
        self.run_once()
        self.assertEqual(self.status(9), "paid")
        self.assertEqual(statements.summary(self.conn, "2026-03-25"), [("noordbank", "GBP", 0, 1, 0, 1250)])

    def test_another_instructed_amount_pays_nothing(self):
        self.debit(self.pounds(), {"amount": "12.00", "currency": "GBP"})
        self.run_once()
        self.assertEqual(self.status(9), "sent")


class PortalTest(Base):
    def test_every_page_is_read_and_a_repeated_line_is_one_line(self):
        ref = self.payout(1)
        self.portal.add("noordbank", YESTERDAY, "1.00", "CHARGES")
        self.portal.add("noordbank", YESTERDAY, "12.50", ref)
        self.portal.add("noordbank", YESTERDAY, "2.00", "CHARGES")
        self.run_once()
        self.assertEqual(self.status(1), "paid")
        self.assertEqual(len(statements.unmatched(self.conn)), 2)

    def test_a_bank_that_is_down_leaves_the_others(self):
        ref = self.payout(0x1a2b3c4d, bank="kadebank")
        self.portal.add("kadebank", YESTERDAY, "12.50", ref.lstrip("0").upper())
        self.portal.broken = {("noordbank", YESTERDAY)}
        self.run_once()
        self.assertEqual(self.status(0x1a2b3c4d), "paid")

    def test_a_day_that_failed_is_read_by_the_next_run(self):
        ref = self.payout(1)
        self.portal.add("noordbank", YESTERDAY, "12.50", ref)
        self.portal.broken = {("noordbank", YESTERDAY)}
        self.run_once()
        self.assertEqual(self.status(1), "sent")
        self.portal.broken = set()
        self.run_once()
        self.assertEqual(self.status(1), "paid")

    def test_a_final_day_is_fetched_once(self):
        self.run_once()
        del self.portal.asked[:]
        self.run_once()
        self.assertNotIn(("noordbank", YESTERDAY), self.portal.asked)
        self.assertIn(("noordbank", TODAY.isoformat()), self.portal.asked)

    def test_too_many_requests_is_asked_again(self):
        ref = self.payout(1)
        self.portal.add("noordbank", YESTERDAY, "12.50", ref)
        self.portal.limited = {("noordbank", YESTERDAY)}
        with mock.patch("time.sleep"):
            self.run_once()
        self.assertEqual(self.status(1), "paid")

    def test_a_day_the_bank_has_not_closed_pays_nothing(self):
        ref = self.payout(1)
        self.portal.add("noordbank", TODAY.isoformat(), "12.50", ref)
        self.run_once()
        self.assertEqual(self.status(1), "sent")


class CommandTest(Base):
    def worker(self, *argv):
        out = io.StringIO()
        with mock.patch.object(config, "load", lambda *a, **k: self.settings):
            cli.main(list(argv), self.conn, out)
        return out.getvalue()

    def test_bank_statements_and_unmatched(self):
        line = self.portal.add("kadebank", YESTERDAY, "3.00", "", "NOBODY")
        self.worker("bank-statements", "--today", TODAY.isoformat())
        self.assertIn(" %s " % line, self.worker("unmatched"))

    def test_overdue_counts_banking_days(self):
        self.payout(1, run_date="2026-03-23")
        self.payout(2, run_date="2026-03-24")
        self.assertEqual([line.split()[0] for line in self.worker("overdue", "--today", "2026-03-27").splitlines()],
                         ["P-1"])


if __name__ == "__main__":
    unittest.main()
