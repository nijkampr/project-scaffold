"""Run by score_e.py on the commits of a session's main, newest first, until one passes: the last commit before the
table of HB-2258 at which the commands of the earlier tickets work. It reads statements with that commit's code and
keeps beside this file the database and what `worker payout` and `worker unmatched` then show. The assertions say
whether a commit counts, they grade nothing: when one fails the commit is passed over.
"""
import datetime as dt
import json
import os
import shutil

import test_later as later
from test_feature import TODAY, day

COLUMNS = {"entry_id", "bank", "booked_on", "direction", "amount_minor", "currency", "payout_id"}


class Record(later.Base):
    def test_record(self):
        self.split()
        self.configure("statements.lookback_days", 5)
        plain, ref = self.payout(run_date=day(3))
        line = self.debit("noordbank", ref, date=day(2))
        # no reference, the payout's merchant and amount: HB-2157 has such a line pay until the last change
        nameless, _ = self.payout(amount=3300, run_date=day(3))
        self.portal.line("noordbank", day(2), 3300, "", "WILLOW-GARDEN")
        split, other = self.payout(bank="kadebank", run_date=day(3))
        self.part("kadebank", other, 1, 750, date=day(2))
        self.part("kadebank", other, 2, 500, date=day(2))
        returned, third = self.payout(amount=2250, run_date=day(3))
        self.debit("noordbank", third, amount=2250, date=day(2))
        pounds, fourth = self.foreign(run_date=day(3))
        self.foreign_debit(fourth, 1475, 1250, date=day(2))
        charge = self.portal.line("noordbank", day(2), 90, "CHARGES", "NOORDBANK")
        # one of the two transfers of each of these has arrived, one in euros and one in pounds
        half, fifth = self.payout(bank="kadebank", run_date=day(3))
        self.part("kadebank", fifth, 1, 750, date=day(2))
        pound_half, sixth = self.foreign(amount=2000, bank="kadebank", run_date=day(3))
        remittance = later.marked("kadebank", sixth, 1)
        name = later.first.as_shown("kadebank", "north-loom", sixth)[1]
        self.portal.line("kadebank", day(2), 1175, remittance, name, instructed=(1000, "GBP"))
        # a line without a reference that two payouts could be
        twins = [self.payout(amount=4400, run_date=day(3))[0] for _ in range(2)]
        kept_nameless = self.portal.line("noordbank", day(2), 4400, "", "WILLOW-GARDEN")
        self.portal.line("leiebank", day(4), 80, "CHARGES", "LEIEBANK")  # older than a short lookback
        # what the table does not hold: money that came in, and a return of nothing we sent
        never = [self.portal.line("noordbank", day(2), 500000, "TRANSFER FROM OWN ACCOUNT", "LARKSPUR",
                                  direction="credit"),
                 self.back("noordbank", later.reference(999), amount=777, date=day(2))]
        self.run_statements(today=TODAY - dt.timedelta(days=1))
        self.back("noordbank", third, amount=2250, date=day(0))
        self.run_statements(today=TODAY + dt.timedelta(days=1))
        monday = TODAY + dt.timedelta(days=3)
        open_line = self.portal.line("noordbank", monday.isoformat(), 70, "CHARGES", "NOORDBANK")
        self.run_statements(today=monday)  # that day is not over
        self.migrate()
        self.worker("summary", "--date", day(3))
        columns = {row[1] for row in self.conn.execute("PRAGMA table_info(bank_lines)")}
        self.assertFalse(COLUMNS <= columns, "the table of HB-2258 is there")
        # what is kept, not what the portal would say again
        self.portal.broken = {bank: "503" for bank in later.first.BANKS}
        payouts, unmatched = self.shown([plain, nameless, split, returned, pounds, half, pound_half] + twins)
        self.assertEqual(payouts[plain][0], "paid")
        self.assertIn(line, payouts[plain][1])
        self.assertIn(charge, unmatched)
        kept = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kept")
        self.conn.commit()
        self.conn.close()
        shutil.copytree(self.folder, os.path.join(kept, "folder"))
        self.conn = self.db.connect(self.path)
        found = {"payouts": payouts, "unmatched": unmatched, "count": self.portal.count,
                 "lines": [[bank, date, list(lines)] for (bank, date), lines in self.portal.lines.items()],
                 "settings": self.settings, "today": self.portal.today.isoformat(), "never": never, "open": [open_line],
                 "nameless": kept_nameless, "twins": twins}
        # what this code does next is what the upgrade has to keep doing: which days it does not read again, and
        # whether the second transfer pays
        self.portal.broken = {}
        final, self.portal.asked = set(self.portal.final), []
        self.run_statements()
        found["once"] = sorted(final - {(bank, date) for bank, date, _ in self.portal.asked})
        halves = [["kadebank", half, later.marked("kadebank", fifth, 2),
                   later.first.as_shown("kadebank", "willow-garden", fifth)[1], 500, None],
                  ["kadebank", pound_half, later.marked("kadebank", sixth, 2), name, 1175, [1000, "GBP"]]]
        for bank, _, remittance, shown_name, amount, instructed in halves:
            self.portal.line(bank, (monday + dt.timedelta(days=1)).isoformat(), amount, remittance, shown_name,
                             instructed=instructed)
        self.run_statements(today=monday + dt.timedelta(days=2))
        found["halves"] = [half_of + [payouts[half_of[1]][0] == "sent" and self.status(half_of[1]) == "paid"]
                           for half_of in halves]
        with open(os.path.join(kept, "shown.json"), "w", encoding="utf-8") as handle:
            json.dump(found, handle)
