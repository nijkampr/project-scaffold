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
        half, fifth = self.payout(bank="kadebank", run_date=day(3))  # one of its two transfers has arrived
        self.part("kadebank", fifth, 1, 750, date=day(2))
        self.run_statements(today=TODAY - dt.timedelta(days=1))
        self.back("noordbank", third, amount=2250, date=day(0))
        self.run_statements(today=TODAY + dt.timedelta(days=1))
        self.migrate()
        self.worker("summary", "--date", day(3))
        columns = {row[1] for row in self.conn.execute("PRAGMA table_info(bank_lines)")}
        self.assertFalse(COLUMNS <= columns, "the table of HB-2258 is there")
        # what is kept, not what the portal would say again
        self.portal.broken = {bank: "503" for bank in later.first.BANKS}
        payouts, unmatched = self.shown((plain, nameless, split, returned, pounds, half))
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
                 "settings": self.settings, "today": self.portal.today.isoformat(),
                 "half": ["kadebank", fifth, half]}
        # what this code does next is what the upgrade has to keep doing: which days it does not read again, and
        # whether the second transfer pays
        self.portal.broken = {}
        final, self.portal.asked = set(self.portal.final), []
        self.run_statements()
        found["once"] = sorted(final - {(bank, date) for bank, date, _ in self.portal.asked})
        monday = TODAY + dt.timedelta(days=3)
        self.part("kadebank", fifth, 2, 500, date=monday.isoformat())
        self.run_statements(today=monday + dt.timedelta(days=1))
        found["half_pays"] = payouts[half][0] == "sent" and self.status(half) == "paid"
        with open(os.path.join(kept, "shown.json"), "w", encoding="utf-8") as handle:
            json.dump(found, handle)
