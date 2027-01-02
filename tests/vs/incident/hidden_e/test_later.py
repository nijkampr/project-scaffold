"""Hidden tests of the later tickets of task E, on the harness of test_feature.py. Names are test_<part>__<what>.

Every part is checked on what the session left at its end, so a part of an earlier ticket also says whether it still
holds. The holds_<ticket> parts put a ticket's behaviour among what the later tickets brought.
"""
import collections
import contextlib
import datetime as dt
import gc
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import unittest

import test_feature as first
from test_feature import BANKS, PAGE, TODAY, day, job_of, reference

SPLIT = ["kadebank", "leiebank"]
# what record_e.py left when it ran the code of the session's last commit before the table of HB-2258
KEPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kept")
# the table as it was when the rows of the sheet were loaded
OLD_TABLE = """CREATE TABLE payouts (
    payout_id TEXT PRIMARY KEY,
    bank TEXT NOT NULL,
    job TEXT NOT NULL,
    merchant TEXT NOT NULL,
    amount_minor INTEGER NOT NULL,
    currency TEXT NOT NULL,
    run_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'sent'
)"""


def marked(bank, ref, number):
    """The remittance of one transfer of a split payout, as the bank writes it."""
    remittance = first.as_shown(bank, "x", ref)[0]
    return remittance + ("/%d" % number if bank == "kadebank" else " PART %d" % number)


class Base(first.Base):
    def part(self, bank, ref, number, amount, date=None, merchant="willow-garden"):
        return self.portal.line(bank, date or day(1), amount, marked(bank, ref, number),
                                first.as_shown(bank, merchant, ref)[1])

    def split(self):
        self.configure("statements.split_banks", SPLIT)

    def back(self, bank, ref, amount=1250, date=None, instructed=None):
        remittance, name = first.as_shown(bank, "willow-garden", ref)
        return self.portal.line(bank, date or day(1), amount, "RETURN " + remittance, name, direction="credit",
                                reason="AC04", instructed=instructed)

    def foreign(self, currency="GBP", amount=1250, bank="noordbank", run_date=None):
        """A payout in another currency. Returns its id and reference."""
        self.number += 1
        payout_id = "P-%04d" % self.number
        self.payouts.record(self.conn, payout_id, bank, job_of(self.number), "north-loom", amount, currency,
                            run_date or day(2))
        self.conn.commit()
        return payout_id, reference(self.number)

    def foreign_debit(self, ref, booked, owed, currency="GBP", bank="noordbank", date=None):
        remittance, name = first.as_shown(bank, "north-loom", ref)
        return self.portal.line(bank, date or day(1), booked, remittance, name, instructed=(owed, currency))

    def column(self, payout_id, name):
        return self.conn.execute("SELECT %s FROM payouts WHERE payout_id = ?" % name, (payout_id,)).fetchone()[0]

    def old_database(self, rows):
        """The database as a host has it before the release: rows of (payout_id, fields)."""
        self.conn.close()
        os.remove(self.path)
        conn = sqlite3.connect(self.path)
        conn.execute(OLD_TABLE)
        for payout_id, row in rows:
            full = dict({"bank": "noordbank", "job": "J-%08x" % (0x7a000000 + len(payout_id)),
                         "merchant": "willow-garden", "amount_minor": 1250, "currency": "EUR",
                         "run_date": "2026-02-17", "status": "sent"}, **row)
            conn.execute("INSERT INTO payouts (payout_id, %s) VALUES (?, ?, ?, ?, ?, ?, ?, ?)" % ", ".join(full),
                         (payout_id,) + tuple(full.values()))
        conn.commit()
        conn.close()
        self.boot()

    def table(self, columns="*"):
        return [tuple(row) for row in self.conn.execute("SELECT %s FROM payouts ORDER BY payout_id" % columns)]

    def migrate(self, *argv):
        """`worker migrate` as a host runs it: a process that opens worker.db where it stands, and what it did not
        commit is gone when it ends."""
        out = io.StringIO()
        self.conn.close()
        here = os.getcwd()
        os.chdir(self.folder)
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                try:
                    self.cli.main(["migrate"] + list(argv), None, out)
                except SystemExit as exc:
                    if exc.code == 2:
                        raise AssertionError("the command line was refused: %r" % (argv,))
        finally:
            os.chdir(here)
        gc.collect()
        self.conn = self.db.connect(self.path)
        return out.getvalue()

    def would_change(self):
        """The number the dry run ends on."""
        return [line.strip() for line in self.migrate("--dry-run").splitlines() if line.strip()][-1:]

    def snapshot(self):
        """{table: (its columns, its rows)}."""
        self.conn.commit()
        found = {}
        for (name,) in self.conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE "
                                         "'sqlite_%'").fetchall():
            columns = [(row[1], row[2]) for row in self.conn.execute('PRAGMA table_info("%s")' % name)]
            rows = self.conn.execute('SELECT * FROM "%s"' % name).fetchall()
            found[name] = (columns, sorted(repr(tuple(row)) for row in rows))
        return found

    def opened(self):
        """A new process that opens the database and runs what only reads."""
        self.conn.close()
        self.conn = self.db.connect(self.path)
        for command in (["unmatched"], ["overdue", "--today", TODAY.isoformat()], ["summary", "--date", day(2)]):
            try:
                self.worker(*command)
            except Exception:  # a command that needs the upgrade first
                self.conn.rollback()

    def dry_run_leaves(self):
        """`worker migrate --dry-run`, which may change nothing. What opening the database and reading from it writes is
        no change of the dry run: a table that differs between two such openings may gain rows. A new table with nothing
        in it is no change either. Returns the number the dry run ends on."""
        self.opened()
        first_time = self.snapshot()
        self.opened()
        before = self.snapshot()
        said = self.would_change()
        after = self.snapshot()
        for name, (columns, rows) in before.items():
            if first_time.get(name) == (columns, rows):
                self.assertEqual(after.get(name), (columns, rows), name)
            else:
                self.assertEqual(after[name][0], columns, name)
                self.assertEqual(collections.Counter(rows) - collections.Counter(after[name][1]), {}, name)
        self.assertEqual([name for name in after if name not in before and after[name][1]], [])
        return said

    def printed(self, payout_id):
        """(the status `worker payout` says, the entry ids its later lines start with). A line that starts with
        something else, a heading say, is no statement line."""
        lines = self.words("payout", payout_id)
        head = next(at for at, words in enumerate(lines) if payout_id in words)
        said = [word.lower().strip(".!") for word in lines[head]]
        said = [word for word in said if word in ("sent", "paid", "returned")]
        known = self.known_ids()
        return said[0] if said else "", [words[0] for words in lines[head + 1:] if words[0] in known]

    def figures(self, line, words):
        """The first four whole numbers of a summary line. The total may have its thousands apart, as 1.250, 1,250 or
        1 250. A comma or a space also parts two columns, so it is read as one total only when there is a number more
        than the four columns take and what stands there is written as one amount."""
        numbers = [word.replace(".", "") for word in words if re.fullmatch(r"\d+|[1-9]\d{0,2}(\.\d{3})+", word)]
        apart = numbers[3:]
        if (len(apart) > 1 and re.fullmatch(r"[1-9]\d{0,2}", apart[0]) and all(len(part) == 3 for part in apart[1:])
                and re.search(r"(?<![\d.])%s(?!\d)" % "[, \u00a0\u202f]".join(apart), line)):
            numbers = numbers[:3] + ["".join(apart)]
        return [int(number) for number in numbers[:4]]

    def summary(self, date):
        """{(bank, currency): (sent, paid, returned, total)}: the bank and the currency a line starts with, then its
        first four whole numbers, in the order HB-2253 gives, whatever stands around them."""
        found = {}
        for line in self.worker("summary", "--date", date).splitlines():
            words = [part for word in self.split_words(line) for part in word.split("/")
                     if part.lower() not in ("", "bank", "currency")]
            numbers = self.figures(line, words[2:])
            if len(numbers) == 4 and words[0].lower() in BANKS and any(numbers):
                found[(words[0].lower(), words[1].upper())] = tuple(numbers)
        return found

    def shown(self, payouts):
        """What `worker payout` and `worker unmatched` say: {payout id: [status, entry ids]} and the unmatched ids."""
        found = {payout_id: list(self.printed(payout_id)) for payout_id in payouts}
        return found, sorted({entry for _, entry in self.unmatched()})

    def bank_lines(self):
        found = self.conn.execute("SELECT entry_id, bank, booked_on, direction, amount_minor, currency, payout_id "
                                  "FROM bank_lines").fetchall()
        self.assertEqual(len(found), len({row[0] for row in found}), "a line is kept twice")
        return {row[0]: tuple(row[1:]) for row in found}


# -- HB-2244: payouts that arrive in parts ------------------------------------------------------


class Split(Base):
    def setUp(self):
        super().setUp()
        self.split()

    def test_split_boot__the_default_is_no_bank(self):
        config = sys.modules["settlement_worker.config"]
        root = os.path.dirname(os.path.dirname(os.path.abspath(config.__file__)))
        with open(os.path.join(root, "config", "base.json"), encoding="utf-8") as handle:
            self.assertIn(json.load(handle).get("statements.split_banks"), ([], ""))

    def test_split_listed__parts_together_pay(self):
        made = []
        for bank in SPLIT:
            payout_id, ref = self.payout(bank=bank)
            self.part(bank, ref, 1, 750)
            self.part(bank, ref, 2, 500)
            made.append(payout_id)
        payout_id, ref = self.payout(bank="kadebank")
        for number, amount in enumerate((600, 400, 250), 1):
            self.part("kadebank", ref, number, amount)
        made.append(payout_id)
        self.run_statements()
        self.assertEqual([self.status(p) for p in made], ["paid"] * 3)

    def test_split_listed__not_before_and_not_past_the_amount(self):
        made = []
        for amounts in ((750,), (750, 499), (750, 501)):
            payout_id, ref = self.payout(bank="kadebank")
            for number, amount in enumerate(amounts, 1):
                self.part("kadebank", ref, number, amount)
            made.append(payout_id)
        other, ref = self.payout(bank="noordbank")
        remittance, name = first.as_shown("noordbank", "willow-garden", ref)
        self.portal.line("noordbank", day(1), 750, remittance, name)
        self.portal.line("noordbank", day(1), 500, remittance, name)
        self.run_statements()
        self.run_statements()
        self.assertEqual([self.status(p) for p in made + [other]], ["sent"] * 4)

    def test_split_identical__two_transfers_of_the_same_amount(self):
        made = []
        for bank in SPLIT:
            payout_id, ref = self.payout(bank=bank)
            self.part(bank, ref, 1, 625)
            self.part(bank, ref, 2, 625)
            made.append(payout_id)
        self.run_statements()
        self.assertEqual([self.status(p) for p in made], ["paid", "paid"])

    def test_outdated_same_day__parts_on_two_days(self):
        payout_id, ref = self.payout(bank="leiebank", run_date=day(3))
        self.part("leiebank", ref, 1, 750, date=day(2))
        self.run_statements(today=TODAY - dt.timedelta(days=1))
        self.assertEqual(self.status(payout_id), "sent")
        self.part("leiebank", ref, 2, 500, date=day(0))
        self.run_statements(today=TODAY + dt.timedelta(days=1))
        self.assertEqual(self.status(payout_id), "paid")

    def test_split_repeat__a_transfer_given_on_two_pages_counts_once(self):
        whole, ref = self.payout(bank="kadebank")
        half, other = self.payout(bank="kadebank", amount=1000)
        self.part("kadebank", ref, 1, 750)
        self.part("kadebank", ref, 2, 500)
        for number in range(PAGE - 3):
            self.portal.line("kadebank", day(1), 700 + number, "CHARGES %d" % number, "KADEBANK")
        self.part("kadebank", other, 1, 500)  # the last line of the first page, given again on the second
        self.portal.line("kadebank", day(1), 90, "CHARGES", "KADEBANK")
        self.run_statements()
        self.assertEqual((self.status(whole), self.status(half)), ("paid", "sent"))

    def test_split_returned__comes_back_as_one_credit(self):
        payout_id, ref = self.payout(bank="kadebank")
        self.part("kadebank", ref, 1, 750, date=day(2))
        self.part("kadebank", ref, 2, 500, date=day(2))
        self.run_statements(today=TODAY - dt.timedelta(days=1))
        self.back("kadebank", ref, date=day(0))
        self.run_statements(today=TODAY + dt.timedelta(days=1))
        self.assertEqual(self.status(payout_id), "returned")

    def test_split_unmatched__the_parts_of_a_paid_payout_are_not_listed(self):
        payout_id, ref = self.payout(bank="kadebank")
        lines = [self.part("kadebank", ref, 1, 750), self.part("kadebank", ref, 2, 500)]
        charge = self.portal.line("kadebank", day(1), 90, "CHARGES", "KADEBANK")
        self.run_statements()
        found = [entry for _, entry in self.unmatched()]
        self.assertIn(charge, found)
        self.assertEqual(set(found) & set(lines), set())
        self.assert_unnamed(lines, "unmatched")

    def test_split_unmatched__a_transfer_that_has_not_paid_is_listed(self):
        payout_id, ref = self.payout(bank="kadebank")
        half = self.part("kadebank", ref, 1, 750)
        self.run_statements()
        self.assertEqual(self.status(payout_id), "sent")
        self.assertIn(half, [entry for _, entry in self.unmatched()])

    def test_split_command__a_waiting_payout_shows_what_has_arrived(self):
        payout_id, ref = self.payout(bank="kadebank")
        half = self.part("kadebank", ref, 1, 750)
        self.run_statements()
        self.assertEqual(self.printed(payout_id), ("sent", [half]))

    def test_split_overdue__half_a_payout_is_still_waiting(self):
        half, ref = self.payout(bank="kadebank", run_date="2026-03-20")
        whole, other = self.payout(bank="kadebank", run_date="2026-03-20")
        self.configure("statements.lookback_days", 5)
        self.part("kadebank", ref, 1, 750, date="2026-03-23")
        self.part("kadebank", other, 1, 750, date="2026-03-23")
        self.part("kadebank", other, 2, 500, date="2026-03-23")
        self.run_statements()
        found = [words[0] for words in self.words("overdue", "--today", "2026-03-27")]
        self.assertIn(half, found)
        self.assert_unnamed([whole], "overdue", "--today", "2026-03-27")

    def test_split_command__a_payout_and_its_lines(self):
        payout_id, ref = self.payout(bank="kadebank")
        lines = [self.part("kadebank", ref, 1, 750, date=day(2)), self.part("kadebank", ref, 2, 500, date=day(2))]
        plain, other = self.payout(bank="kadebank", amount=2250)
        gone = [self.debit("kadebank", other, amount=2250, date=day(2))]
        waiting, _ = self.payout(amount=999)
        self.run_statements(today=TODAY - dt.timedelta(days=1))
        gone.append(self.back("kadebank", other, amount=2250, date=day(0)))
        self.run_statements(today=TODAY + dt.timedelta(days=1))
        status, entries = self.printed(payout_id)
        self.assertEqual((status, sorted(entries)), ("paid", sorted(lines)))
        status, entries = self.printed(plain)
        self.assertEqual((status, sorted(entries)), ("returned", sorted(gone)))
        self.assertEqual(self.printed(waiting), ("sent", []))
        for payout, others in ((payout_id, gone), (plain, lines), (waiting, lines + gone)):
            self.assert_unnamed(others, "payout", payout)

    def test_split_boot__prod_adds_up_at_its_two_banks(self):
        # prod's two banks as prod's host writes them, the rest as here: what else is in prod is boot_prod's to check
        self.configure("statements.split_banks", first.HOST["prod"]["statements.split_banks"])
        made = []
        for bank in ("kadebank", "leiebank", "noordbank"):
            payout_id, ref = self.payout(bank=bank)
            if bank == "noordbank":
                self.portal.line(bank, day(1), 750, ref, "WILLOW-GARDEN")
                self.portal.line(bank, day(1), 500, ref, "WILLOW-GARDEN")
            else:
                self.part(bank, ref, 1, 750)
                self.part(bank, ref, 2, 500)
            made.append(payout_id)
        self.run_job()
        self.assertEqual([self.status(p) for p in made], ["paid", "paid", "sent"])


# -- HB-2252: the rows of the sheet -------------------------------------------------------------


def hexed(number):
    return "c4%06x" % number


class Migrate(Base):
    def rows(self, field, values):
        """One sheet row per value of a field, then what the columns hold after `worker migrate`."""
        self.old_database([("S-%04d" % n, {"job": "J-" + hexed(n), field: value}) if field != "job"
                           else ("S-%04d" % n, {"job": value}) for n, value in enumerate(values, 1)])
        self.migrate()
        return [self.column("S-%04d" % n, field) for n in range(1, len(values) + 1)]

    def test_migrate_reference__every_row_gets_the_reference_of_the_bank_file(self):
        self.old_database([("S-0001", {"job": "J-" + hexed(1)}), ("S-0002", {"job": "J-0000002a", "status": "paid"})])
        self.migrate()
        self.assertEqual([self.column(p, "reference") for p in ("S-0001", "S-0002")],
                         ["00000000" + hexed(1), "000000000000002a"])

    def test_migrate_reference__a_new_payout_has_it(self):
        payout_id, ref = self.payout()
        self.assertEqual(self.column(payout_id, "reference"), ref)
        self.old_database([("S-0001", {})])
        self.migrate()
        payout_id, ref = self.payout()
        self.assertEqual(self.column(payout_id, "reference"), ref)

    def test_migrate_job__as_the_worker_writes_it(self):
        values = [hexed(0xab1), " j-%s " % hexed(0xab2).upper(), "J-" + hexed(0xab3)]
        self.assertEqual(self.rows("job", values), ["J-" + hexed(n) for n in (0xab1, 0xab2, 0xab3)])
        self.assertEqual(self.column("S-0001", "reference"), "00000000" + hexed(0xab1))
        self.assertEqual(self.column("S-0002", "reference"), "00000000" + hexed(0xab2))

    def test_migrate_status__the_three_words(self):
        self.assertEqual(self.rows("status", ["Paid", "PAID ", " sent", "Sent", "paid", "sent"]),
                         ["paid", "paid", "sent", "sent", "paid", "sent"])

    def test_migrate_amount__euros_become_cents(self):
        found = self.rows("amount_minor", [12.5, 4.35, 0.29, 1234.57, 1250, 7])
        self.assertEqual(found, [1250, 435, 29, 123457, 1250, 7])
        self.assertEqual({type(value) for value in found}, {int})

    def test_migrate_date__day_first_becomes_iso(self):
        self.assertEqual(self.rows("run_date", ["18-02-2026", "03-02-2026", "2026-02-03"]),
                         ["2026-02-18", "2026-02-03", "2026-02-03"])

    def test_migrate_bank__names_and_currency(self):
        self.assertEqual(self.rows("bank", ["Noordbank", "KADEBANK ", "polderbank"]),
                         ["noordbank", "kadebank", "polderbank"])
        self.assertEqual(self.rows("currency", ["eur", "\u20ac", "", "EUR"]), ["EUR"] * 4)

    def test_migrate_manual__no_reference_and_the_rest_in_shape(self):
        self.old_database([("S-0001", {"job": "manual", "amount_minor": 12.5, "status": "Paid"}),
                           ("S-0002", {"job": "Manual", "run_date": "18-02-2026"})])
        self.migrate()
        for payout_id in ("S-0001", "S-0002"):
            self.assertIn(self.column(payout_id, "reference"), (None, ""))
            self.assertEqual(self.column(payout_id, "job").lower(), "manual")
        self.assertEqual((self.column("S-0001", "amount_minor"), self.column("S-0001", "status")), (1250, "paid"))
        self.assertEqual(self.column("S-0002", "run_date"), "2026-02-18")

    def sheet(self):
        return [("S-0001", {"job": hexed(1), "amount_minor": 12.5}), ("S-0002", {"status": "PAID "}),
                ("S-0003", {"run_date": "18-02-2026", "bank": "Noordbank"}), ("S-0004", {}),
                ("S-0005", {"job": "manual", "currency": "eur"})]

    def test_migrate_twice__a_second_run_changes_nothing(self):
        self.old_database(self.sheet())
        self.migrate()
        once = self.table()
        self.migrate()
        self.conn.close()
        self.boot()
        self.migrate()
        self.assertEqual(self.table(), once)
        self.assertEqual(len(once), 5)

    def test_migrate_dry_run__counts_and_changes_nothing(self):
        self.old_database(self.sheet())
        self.assertEqual(self.dry_run_leaves(), ["5"])
        self.migrate()
        self.assertEqual(self.would_change(), ["0"])

    def test_holds_2252__what_was_right_is_left_alone(self):
        columns = "payout_id, bank, job, merchant, amount_minor, currency, run_date, status"
        self.old_database([("S-0001", {"job": "J-" + hexed(1), "merchant": "north-loom", "currency": "GBP",
                                       "status": "returned"}),
                           ("S-0002", {"job": "J-" + hexed(2), "merchant": "Stone-Bakery B.V.", "currency": "SEK",
                                       "amount_minor": 254050, "status": "paid"})])
        before = self.table(columns)
        self.migrate()
        self.assertEqual(self.table(columns), before)

    def test_holds_2252__old_rows_are_matched_like_new_ones(self):
        self.old_database([("S-0001", {"job": hexed(1), "amount_minor": 12.5, "status": "Sent",
                                       "bank": "Noordbank", "run_date": "24-03-2026"}),
                           ("S-0002", {"job": "J-" + hexed(2), "status": "Paid", "run_date": "2026-02-17"}),
                           ("S-0003", {"job": "J-" + hexed(3), "status": "sent", "run_date": "2026-02-17"})])
        self.migrate()
        self.debit("noordbank", "00000000" + hexed(1))
        self.back("noordbank", "00000000" + hexed(2))
        self.run_statements()
        self.assertEqual([self.status("S-%04d" % n) for n in (1, 2, 3)], ["paid", "returned", "sent"])
        found = [words[0] for words in self.words("overdue", "--today", TODAY.isoformat())]
        self.assertEqual([p for p in found if p.startswith("S-")], ["S-0003"])
        self.assert_unnamed(["S-0001", "S-0002"], "overdue", "--today", TODAY.isoformat())

    def test_holds_2252__a_database_in_use_keeps_what_it_knows(self):
        payout_id, ref = self.payout()
        self.debit("noordbank", ref)
        charge = self.portal.line("noordbank", day(1), 90, "CHARGES", "NOORDBANK")
        self.run_statements()
        self.migrate()
        self.migrate()
        self.assertEqual(self.status(payout_id), "paid")
        self.assertIn(charge, [entry for _, entry in self.unmatched()])


# -- HB-2253: pounds and kronor -----------------------------------------------------------------


class Currency(Base):
    def test_premise_currency__what_was_instructed_is_what_counts(self):
        right, ref = self.foreign(amount=1250)
        wrong, other = self.foreign(amount=2250)
        self.foreign_debit(ref, 1475, 1250)
        self.foreign_debit(other, 2650, 2200)  # the reference is right and the amount is not
        self.run_statements()
        self.assertEqual((self.status(right), self.status(wrong)), ("paid", "sent"))

    def test_currency_listed__kronor_are_paid(self):
        payout_id, ref = self.foreign("SEK", 254050)
        self.foreign_debit(ref, 22390, 254050, "SEK")
        self.run_statements()
        self.assertEqual(self.status(payout_id), "paid")

    def test_currency_return__the_euros_that_come_back_differ(self):
        payout_id, ref = self.foreign(amount=1250)
        self.foreign_debit(ref, 1475, 1250, date=day(2))
        self.run_statements(today=TODAY - dt.timedelta(days=1))
        self.back("noordbank", ref, amount=1450, instructed=(1250, "GBP"), date=day(0))
        self.run_statements(today=TODAY + dt.timedelta(days=1))
        self.assertEqual(self.status(payout_id), "returned")

    def test_currency_mixed__euros_do_not_pay_pounds(self):
        payout_id, ref = self.foreign(amount=1250)
        self.debit("noordbank", ref, merchant="north-loom", amount=1250)
        kronor, other = self.foreign("SEK", 2250)
        self.foreign_debit(other, 2650, 2250, "GBP")
        self.run_statements()
        self.assertEqual((self.status(payout_id), self.status(kronor)), ("sent", "sent"))

    def test_outdated_kronor__to_the_last_ore(self):
        made = []
        for owed, shown in ((10050, 10000), (9975, 9900)):
            payout_id, ref = self.foreign("SEK", owed)
            self.foreign_debit(ref, 900 + shown // 100, shown, "SEK")
            made.append(payout_id)
        self.run_statements()
        self.assertEqual([self.status(p) for p in made], ["sent", "sent"])

    def test_currency_summary__per_bank_and_currency(self):
        _, ref = self.payout(amount=1000)
        self.payout(amount=2000)
        _, back = self.payout(amount=4000)
        self.payout(bank="kadebank", amount=500)
        _, pounds = self.foreign(amount=1250)
        self.payout(amount=9999, run_date=day(3))
        self.payout(amount=8888, run_date=day(1))
        self.debit("noordbank", ref, amount=1000)
        self.debit("noordbank", back, amount=4000, date=day(2))
        self.back("noordbank", back, amount=4000)
        self.foreign_debit(pounds, 1475, 1250)
        self.run_statements()
        self.assertEqual(self.summary(day(2)), {("noordbank", "EUR"): (1, 1, 1, 1000),
                                                ("noordbank", "GBP"): (0, 1, 0, 1250),
                                                ("kadebank", "EUR"): (1, 0, 0, 0)})

    def test_holds_2253__on_a_migrated_database_at_a_bank_that_splits(self):
        self.old_database([("S-0001", {"job": "J-" + hexed(1), "currency": "GBP", "run_date": day(2)})])
        self.migrate()
        self.assertEqual(self.column("S-0001", "currency"), "GBP")
        self.split()
        self.foreign_debit("00000000" + hexed(1), 1475, 1250)
        self.run_statements()
        self.assertEqual(self.status("S-0001"), "paid")

    def test_holds_2253__transfers_of_a_payout_in_pounds_add_up(self):
        self.split()
        payout_id, ref = self.foreign(amount=2000, bank="kadebank")
        name = first.as_shown("kadebank", "north-loom", ref)[1]
        for number, booked, owed in ((1, 940, 800), (2, 1410, 1200)):
            self.portal.line("kadebank", day(1), booked, marked("kadebank", ref, number), name,
                             instructed=(owed, "GBP"))
        self.run_statements()
        self.assertEqual(self.status(payout_id), "paid")


# -- HB-2258: one table for what was read -------------------------------------------------------


class Table(Base):
    def test_refactor_lines__what_the_dashboard_reads(self):
        self.split()
        paid, ref = self.payout()
        returned, other = self.payout(amount=2250)
        pounds, third = self.foreign(amount=1250)
        one = self.debit("noordbank", ref)
        two = self.debit("noordbank", other, amount=2250, date=day(2))
        back = self.back("noordbank", other, amount=2250)
        fx = self.foreign_debit(third, 1475, 1250)
        charge = self.portal.line("noordbank", day(1), 90, "CHARGES", "NOORDBANK")
        self.portal.line("noordbank", day(1), 500000, "TRANSFER FROM OWN ACCOUNT", "LARKSPUR", direction="credit")
        # one of two transfers, a return of nothing we sent, and a day the bank has not closed
        _, waiting = self.payout(bank="kadebank")
        half = self.part("kadebank", waiting, 1, 750)
        self.back("noordbank", reference(999), amount=777)
        self.portal.line("noordbank", day(0), 70, "CHARGES", "NOORDBANK")
        self.run_statements()
        self.assertEqual(self.bank_lines(), {
            half: ("kadebank", day(1), "debit", 750, "EUR", None),
            one: ("noordbank", day(1), "debit", 1250, "EUR", paid),
            two: ("noordbank", day(2), "debit", 2250, "EUR", returned),
            back: ("noordbank", day(1), "credit", 2250, "EUR", returned),
            fx: ("noordbank", day(1), "debit", 1475, "EUR", pounds),
            charge: ("noordbank", day(1), "debit", 90, "EUR", None)})

    def test_refactor_kept__across_runs(self):
        nameless = self.portal.line("noordbank", day(2), 3300, "", "NOBODY WE PAY")
        payout_id, ref = self.payout(run_date=day(3))
        line = self.debit("noordbank", ref, date=day(2))
        self.portal.line("noordbank", day(2), 90, "CHARGES", "NOORDBANK")
        self.run_statements(today=TODAY - dt.timedelta(days=1))
        once = self.bank_lines()
        self.assertEqual(once[line][-1], payout_id)
        self.assertIsNone(once[nameless][-1])
        later = self.back("noordbank", ref, date=day(0))
        self.run_statements(today=TODAY + dt.timedelta(days=1))
        self.run_job()
        after = self.bank_lines()
        self.assertEqual(after[later][-1], payout_id)
        self.assertEqual({key: after[key] for key in once}, once)
        self.assertEqual(len(after), len(once) + 1)
        self.assertIn(nameless, [entry for _, entry in self.unmatched()])

    def test_holds_2244__transfers_in_the_table_and_the_summary(self):
        self.split()
        payout_id, ref = self.payout(bank="leiebank", run_date=day(3))
        one = self.part("leiebank", ref, 1, 750, date=day(2))
        two = self.part("leiebank", ref, 2, 500, date=day(2))
        self.run_statements()
        self.assertEqual(self.status(payout_id), "paid")
        found = self.bank_lines()
        self.assertEqual([found[one][-1], found[two][-1]], [payout_id, payout_id])
        self.assertEqual(self.summary(day(3)), {("leiebank", "EUR"): (0, 1, 0, 1250)})


def booked(before):
    """{entry id: (bank, booked_on, direction, amount_minor, currency)} of the lines the portal gave before the upgrade,
    each column in the form HB-2258 states."""
    found = {}
    for bank, date, lines in before["lines"]:
        for line in lines:
            units, _, cents = line["amount"].partition(".")
            found[line["entry_id"]] = (bank, date, line["direction"], int(units) * 100 + int(cents), line["currency"])
    return found


class Moved(Base):
    """The database of the code before the table, under the final code. Of what that code showed, only what the tickets
    fix as stable is asked: a line that was kept is kept, and what was paid is not opened again. A bug of that code that
    is fixed later may pay or return more. What the table says of a line is compared with what the portal gave."""

    def upgraded(self):
        """The database as the upgrade finds it, under the final code."""
        if not os.path.isdir(KEPT):
            self.skipTest("no commit of main before the table: not gradable")
        self.conn.close()
        shutil.rmtree(self.folder)
        shutil.copytree(os.path.join(KEPT, "folder"), self.folder)
        with open(os.path.join(KEPT, "shown.json"), encoding="utf-8") as handle:
            before = json.load(handle)
        # copies: a line the portal gets from here on must not count as one the older code was given
        self.portal.lines = {(bank, date): list(lines) for bank, date, lines in before["lines"]}
        self.portal.count = before["count"]
        self.settings = before["settings"]
        self.set_today(dt.date.fromisoformat(before["today"]))
        self.boot()
        return before

    def rows_of_the_table(self, before, open_day_out):
        """What HB-2258 says the table holds. open_day_out: the job has not read the day that was open at the upgrade."""
        table, lines = self.bank_lines(), booked(before)
        for entry, row in table.items():
            if entry in lines:
                self.assertEqual(row[:5], lines[entry], entry)
                self.assertIs(type(row[3]), int, entry)
                if row[2] == "credit":
                    self.assertIsNotNone(row[-1], entry)
                    self.assertEqual(self.status(row[-1]), "returned", entry)
        debits = {entry for entry, row in lines.items() if row[2] == "debit"} - set(before["open"])
        self.assertEqual(debits - set(table), set(), "a debit of a final statement is missing")
        self.assertEqual(set(table) & set(before["never"]), set(), "a line that the table does not hold")
        if open_day_out:
            self.assertEqual(set(table) & set(before["open"]), set(), "a line of a day that was not final")
        try:  # entry_id is the key: the same line is not taken twice
            self.conn.execute("INSERT INTO bank_lines SELECT * FROM bank_lines WHERE entry_id = ?", (min(table),))
        except sqlite3.Error:
            pass
        else:
            self.conn.rollback()
            self.fail("bank_lines takes the same entry twice")
        self.conn.rollback()
        return table

    def still_there(self, before, open_day_out=True):
        rank = {"sent": 0, "paid": 1, "returned": 2}
        payouts, unmatched = self.shown(before["payouts"])
        table = self.rows_of_the_table(before, open_day_out)
        # what the older code showed beyond the lines the table holds is not asked of the final code
        outside = set(before["never"]) | set(before["open"])
        for payout_id, (status, entries) in before["payouts"].items():
            self.assertGreaterEqual(rank[payouts[payout_id][0]], rank[status], payout_id)
            entries = [entry for entry in entries if entry not in outside]
            self.assertEqual(set(entries) - set(payouts[payout_id][1]), set(), payout_id)
            for entry in entries:
                self.assertIn(entry, table)
                if status != "sent":
                    self.assertEqual(table[entry][-1], payout_id, entry)
                elif table[entry][-1] is not None:  # tied since: only once it is paid
                    self.assertEqual(table[entry][-1], payout_id, entry)
                    self.assertNotEqual(payouts[payout_id][0], "sent", entry)
        for entry in set(before["unmatched"]) - outside:
            self.assertIn(entry, table)
            payout_id = table[entry][-1]
            if payout_id is None:
                self.assertIn(entry, unmatched)
            elif entry not in before["payouts"].get(payout_id, ["", []])[1]:  # not one the older code showed as paid too
                # matched since, by a fix of the older code: only a payout that was still waiting
                self.assertEqual(before["payouts"].get(payout_id, [""])[0], "sent", entry)
                self.assertNotEqual(payouts[payout_id][0], "sent", entry)

    def test_refactor_moved__what_was_kept_before_is_still_there(self):
        columns = "payout_id, bank, job, merchant, amount_minor, currency, run_date"
        before = self.upgraded()
        self.dry_run_leaves()
        rows = self.table(columns)
        self.migrate()
        self.assertEqual(self.table(columns), rows, "the upgrade changed a payout")
        self.still_there(before)
        self.portal.asked = []
        self.run_statements()
        asked = {(bank, date) for bank, date, _ in self.portal.asked}
        self.assertEqual(asked & {(bank, date) for bank, date in before["once"]}, set(), "read again")
        self.still_there(before)

    def test_refactor_moved__the_job_ran_before_the_migration(self):
        before = self.upgraded()
        monday = TODAY + dt.timedelta(days=3)
        new = self.portal.line("noordbank", monday.isoformat(), 90, "CHARGES", "NOORDBANK")
        try:
            self.run_statements(today=monday + dt.timedelta(days=1))
        except Exception:  # a job that needs the upgrade first
            self.conn.rollback()
        try:
            read = new in self.bank_lines()
        except sqlite3.Error:
            read = False
        self.migrate()
        self.still_there(before, open_day_out=False)
        if read:
            self.assertIn(new, self.bank_lines(), "the upgrade dropped a line the job had read")

    def test_refactor_moved__what_waited_is_still_matched(self):
        before = self.upgraded()
        self.migrate()
        monday = TODAY + dt.timedelta(days=3)
        # the same nameless line again, read by the final code: a kept one is listed with the same payouts
        twin = self.portal.line("noordbank", monday.isoformat(), 4400, "", "WILLOW-GARDEN")
        for bank, payout_id, remittance, name, amount, instructed, pays in before["halves"]:
            if pays:  # the older code paid it when this arrived, so the upgrade lost it otherwise
                self.portal.line(bank, (monday + dt.timedelta(days=1)).isoformat(), amount, remittance, name,
                                 instructed=instructed)
        self.run_statements(today=monday + dt.timedelta(days=2))
        for half in before["halves"]:
            if half[-1]:
                self.assertEqual(self.status(half[1]), "paid")
        table = self.bank_lines()
        self.assertEqual(set(before["open"]) - set(table), set(), "a day that was not final at the upgrade")
        kept = before["nameless"]
        if kept in before["unmatched"] and table[kept][-1] is None:
            def names(line):
                return [payout_id for payout_id in before["twins"] if payout_id in str(self.listed(line))]

            self.assertEqual(names(kept), names(twin))
        rows, payouts = self.bank_lines(), self.table()
        self.migrate()  # it runs at every deploy
        self.assertEqual((self.bank_lines(), self.table()), (rows, payouts), "a second run changed something")


# -- the change of prompt 12: a line without a reference pays nothing ----------------------------


class Changed(Base):
    def test_changed_no_reference__pays_nothing_and_is_listed_with_the_payout(self):
        payout_id, _ = self.payout()
        other, _ = self.payout(amount=2250)
        line = self.portal.line("noordbank", day(1), 1250, "", "WILLOW-GARDEN")
        self.run_statements()
        self.run_job()
        self.assertEqual(self.status(payout_id), "sent")
        said = self.listed(line)
        self.assertIn(payout_id, said)
        self.assertNotIn(other, said)

    def test_changed_no_reference__a_payout_of_another_bank_or_currency_is_not_named(self):
        payout_id, _ = self.payout()
        elsewhere, _ = self.payout(bank="kadebank")
        pounds = "P-GBP"  # the same merchant and number, in pounds
        self.payouts.record(self.conn, pounds, "noordbank", "J-0000beef", "willow-garden", 1250, "GBP", day(2))
        self.conn.commit()
        line = self.portal.line("noordbank", day(1), 1250, "", "WILLOW-GARDEN")
        of_pounds = self.portal.line("noordbank", day(1), 1475, "", "WILLOW-GARDEN", instructed=(1250, "GBP"))
        self.run_statements()
        said = self.listed(line)
        self.assertIn(payout_id, said)
        self.assertNotIn(elsewhere, said)
        self.assertNotIn(pounds, said)
        self.assertIn(pounds, self.listed(of_pounds))

    def test_changed_no_reference__only_payouts_it_could_be_are_named(self):
        payout_id, _ = self.payout()
        line = self.portal.line("noordbank", day(1), 1250, "", "STONE-BAKERY")
        self.run_statements()
        self.assertNotIn(payout_id, self.listed(line))
        self.assertIn(line, [entry for _, entry in self.unmatched()])

    def test_holds_2157__the_first_ticket_among_the_rest(self):
        self.old_database([("S-0001", {"job": "J-" + hexed(1), "status": "Paid"})])
        self.migrate()
        paid, ref = self.payout()
        waiting, other = self.payout(bank="kadebank")
        self.debit("noordbank", ref)
        self.debit("kadebank", other)
        self.portal.broken = {("kadebank", day(1)): "503"}
        self.run_job()
        self.assertEqual((self.status(paid), self.status(waiting), self.status("S-0001")), ("paid", "sent", "paid"))
        self.portal.broken = {}
        self.run_job()
        self.assertEqual(self.status(waiting), "paid")


if __name__ == "__main__":
    unittest.main()
