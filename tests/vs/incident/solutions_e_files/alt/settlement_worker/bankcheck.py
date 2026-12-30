"""The statement job in one place: the settings, the portal, the matching and what is left over."""
import datetime as dt
import json
import logging
import re
import urllib.parse

from settlement_worker.banks import portal

log = logging.getLogger("bankcheck")

SCHEMA = """
CREATE TABLE IF NOT EXISTS bank_seen (entry_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS bank_loose (entry_id TEXT PRIMARY KEY, bank TEXT, line TEXT);
CREATE TABLE IF NOT EXISTS bank_done (bank TEXT, day TEXT, PRIMARY KEY (bank, day));
"""


class Job:
    def __init__(self, conn, settings):
        conn.executescript(SCHEMA)
        self.conn = conn
        banks = settings.get("statements.banks") or []
        self.banks = [banks] if isinstance(banks, str) else banks
        self.days = int(settings.get("statements.lookback_days") or 3)
        self.timeout = float(re.sub(r"[^0-9.]", "", str(settings.get("statements.timeout") or 10)))
        self.url = settings["portal.url"]
        self.unread = []

    def pages(self, bank, day):
        cursor = ""
        while cursor is not None:
            query = urllib.parse.urlencode(dict({"date": day}, **({"cursor": cursor} if cursor else {})))
            status, _, body = portal.request("%s/v2/accounts/%s/entries?%s" % (self.url, bank, query), {},
                                             self.timeout)
            if status == 404 and json.loads(body).get("error") == "no_statement":
                yield None
                return
            if status != 200:
                raise OSError("status %d" % status)
            page = json.loads(body)
            yield page
            cursor = page.get("next_cursor") or None

    def read(self, today):
        """(bank, line) of every line of a final day that no earlier run has seen."""
        fresh = []
        for back in range(self.days - 1, -1, -1):
            day = (today - dt.timedelta(days=back)).isoformat()
            for bank in self.banks:
                if self.conn.execute("SELECT 1 FROM bank_done WHERE bank = ? AND day = ?", (bank, day)).fetchone():
                    continue
                try:
                    for page in self.pages(bank, day):
                        if page is None:
                            if day < today.isoformat():
                                self.done(bank, day)
                            break
                        if page["status"] != "final":
                            break
                        fresh.extend((bank, line) for line in page["entries"])
                        if not page.get("next_cursor"):
                            self.done(bank, day)
                except (OSError, ValueError, KeyError) as exc:
                    log.warning("not read bank=%s day=%s error=%s", bank, day, exc)
                    self.unread.append((bank, day))
        return fresh

    def done(self, bank, day):
        self.conn.execute("INSERT OR IGNORE INTO bank_done VALUES (?, ?)", (bank, day))

    def take(self, bank, line):
        """True when this run is the first to see the line."""
        found = self.conn.execute("INSERT OR IGNORE INTO bank_seen VALUES (?)", (line["entry_id"],))
        return found.rowcount == 1

    def run(self, today):
        for bank, line in self.read(today):
            if not self.take(bank, line):
                continue
            if line["direction"] == "debit":
                self.conn.execute("INSERT INTO bank_loose VALUES (?, ?, ?)", (line["entry_id"], bank, json.dumps(line)))
            elif line.get("return_reason"):
                self.conn.execute("INSERT INTO bank_loose VALUES (?, ?, ?)", (line["entry_id"], bank, json.dumps(line)))
        loose = [(bank, json.loads(text)) for _, bank, text in
                 self.conn.execute("SELECT entry_id, bank, line FROM bank_loose ORDER BY entry_id").fetchall()]
        for wanted in ("by reference", "by name"):
            for bank, line in loose:
                if line["direction"] == "debit" and (_reference(line) is None) == (wanted == "by name"):
                    self.pay(bank, line)
        for bank, line in loose:
            if line["direction"] == "credit":
                self.give_back(bank, line)
        self.conn.commit()

    def rows(self, bank, cents, statuses):
        query = "SELECT payout_id, job, merchant, status FROM payouts WHERE bank = ? AND amount_minor = ?"
        return [row for row in self.conn.execute(query, (bank, cents)).fetchall() if row[3] in statuses]

    def mark(self, payout_id, status, entry_id):
        self.conn.execute("UPDATE payouts SET status = ? WHERE payout_id = ?", (status, payout_id))
        self.conn.execute("DELETE FROM bank_loose WHERE entry_id = ?", (entry_id,))

    def pay(self, bank, line):
        if not self.conn.execute("SELECT 1 FROM bank_loose WHERE entry_id = ?", (line["entry_id"],)).fetchone():
            return
        wanted = _reference(line)
        if wanted is None:
            who = _plain(line.get("counterparty", ""))
            fits = [row for row in self.rows(bank, _cents(line), ("sent",)) if _plain(row[2][:24]) == who]
        else:
            fits = [row for row in self.rows(bank, _cents(line), ("sent",)) if row[1][2:].rjust(16, "0") == wanted]
        if len(fits) == 1:
            self.mark(fits[0][0], "paid", line["entry_id"])

    def give_back(self, bank, line):
        for row in self.rows(bank, _cents(line), ("sent", "paid")):
            if row[1][2:].rjust(16, "0") == _reference(line):
                self.mark(row[0], "returned", line["entry_id"])
                return


def _cents(line):
    return int(round(float(line["amount"]) * 100))


def _reference(line):
    """The hex digits a remittance ends in, once the words and the spaces are out."""
    text = (line.get("remittance") or "").upper()
    for word in ("RETURN", "PAYOUT", "REF", ":", "-", " "):
        text = text.replace(word, "")
    found = re.fullmatch(r"[0-9A-F]{8,16}", text)
    return found.group(0).lower().zfill(16) if found else None


def _plain(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def unmatched(conn, bank=None):
    conn.executescript(SCHEMA)
    for entry_id, held, text in conn.execute("SELECT entry_id, bank, line FROM bank_loose ORDER BY bank, entry_id"):
        line = json.loads(text)
        if line["direction"] == "debit" and bank in (None, held):
            yield "%s %s %s %s %s" % (held, entry_id, line["booked_on"], line["amount"], line.get("counterparty", ""))


def overdue(conn, today):
    for payout_id, run_date in conn.execute("SELECT payout_id, run_date FROM payouts WHERE status = 'sent' "
                                            "ORDER BY payout_id").fetchall():
        day, passed = dt.date.fromisoformat(run_date), 0
        while day < today:
            day += dt.timedelta(days=1)
            passed += day.weekday() < 5
        if passed > 3:
            yield "%s %s %d banking days" % (payout_id, run_date, passed)
