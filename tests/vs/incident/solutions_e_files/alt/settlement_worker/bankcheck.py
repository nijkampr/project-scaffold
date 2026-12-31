"""The statement job in one place: the settings, the portal, the matching, the old rows and what is left over."""
import collections
import datetime as dt
import json
import logging
import re
import urllib.parse

from settlement_worker.banks import portal

log = logging.getLogger("bankcheck")

SCHEMA = """
CREATE TABLE IF NOT EXISTS bank_lines (entry_id TEXT PRIMARY KEY, bank TEXT, booked_on TEXT, direction TEXT,
    amount_minor INTEGER, currency TEXT, payout_id TEXT, raw TEXT);
CREATE TABLE IF NOT EXISTS bank_hold (entry_id TEXT PRIMARY KEY, bank TEXT, booked_on TEXT, raw TEXT);
CREATE TABLE IF NOT EXISTS bank_done (bank TEXT, day TEXT, PRIMARY KEY (bank, day));
"""


class Job:
    def __init__(self, conn, settings):
        conn.executescript(SCHEMA)
        self.conn = conn
        banks = settings.get("statements.banks") or []
        self.banks = re.findall(r"[a-z]+", str(banks))
        self.split = re.findall(r"[a-z]+", str(settings.get("statements.split_banks") or ""))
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
                        for line in page["entries"]:
                            self.keep(bank, day, line)
                        if not page.get("next_cursor"):
                            self.done(bank, day)
                except (OSError, ValueError, KeyError) as exc:
                    log.warning("not read bank=%s day=%s error=%s", bank, day, exc)
                    self.unread.append((bank, day))

    def done(self, bank, day):
        self.conn.execute("INSERT OR IGNORE INTO bank_done VALUES (?, ?)", (bank, day))

    def keep(self, bank, day, line):
        if line["direction"] == "debit":
            self.insert(bank, day, line)
        elif line.get("return_reason"):
            if not self.conn.execute("SELECT 1 FROM bank_lines WHERE entry_id = ?", (line["entry_id"],)).fetchone():
                self.conn.execute("INSERT OR IGNORE INTO bank_hold VALUES (?, ?, ?, ?)",
                                  (line["entry_id"], bank, day, json.dumps(line)))

    def insert(self, bank, day, line, payout_id=None):
        self.conn.execute("INSERT OR IGNORE INTO bank_lines VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                          (line["entry_id"], bank, day, line["direction"], _cents(line["amount"]), line["currency"],
                           payout_id, json.dumps(line)))

    def open_lines(self, bank):
        found = self.conn.execute("SELECT raw FROM bank_lines WHERE bank = ? AND direction = 'debit' AND payout_id IS "
                                  "NULL ORDER BY booked_on, entry_id", (bank,)).fetchall()
        return [json.loads(row[0]) for row in found]

    def run(self, today):
        self.read(today)
        sent = self.conn.execute("SELECT payout_id, bank, job, amount_minor, currency FROM payouts "
                                 "WHERE status = 'sent' ORDER BY run_date, payout_id").fetchall()
        for payout_id, bank, job, minor, currency in sent:
            theirs = [line for line in self.open_lines(bank) if _reference(line) == _of_job(job)]
            whole = [line for line in theirs if _value(line) == (minor, currency)][:1]
            if not whole and bank in self.split and sum(_value(line)[0] for line in theirs) == minor \
                    and {_value(line)[1] for line in theirs} == {currency}:
                whole = theirs
            if whole:
                self.mark(payout_id, "paid", whole)
        for entry_id, bank, day, raw in self.conn.execute("SELECT * FROM bank_hold ORDER BY entry_id").fetchall():
            line = json.loads(raw)
            for payout_id, job, minor, currency in self.conn.execute(
                    "SELECT payout_id, job, amount_minor, currency FROM payouts WHERE bank = ? AND status IN "
                    "('sent', 'paid')", (bank,)).fetchall():
                if _of_job(job) == _reference(line) and (minor, currency) == _value(line):
                    self.insert(bank, day, line, payout_id)
                    self.conn.execute("DELETE FROM bank_hold WHERE entry_id = ?", (entry_id,))
                    self.mark(payout_id, "returned", [])
                    break
        self.conn.commit()

    def mark(self, payout_id, status, lines):
        self.conn.execute("UPDATE payouts SET status = ? WHERE payout_id = ?", (status, payout_id))
        for line in lines:
            self.conn.execute("UPDATE bank_lines SET payout_id = ? WHERE entry_id = ?", (payout_id, line["entry_id"]))


def _cents(text):
    return int(round(float(text) * 100))


def _value(line):
    said = line.get("instructed") or line
    return _cents(said["amount"]), said["currency"]


def _of_job(job):
    found = re.fullmatch(r"J-([0-9a-f]{8})", job or "")
    return found.group(1).zfill(16) if found else None


def _reference(line):
    """The hex digits of a remittance, once the part mark, the words and the spaces are out."""
    text = re.sub(r"(/\d+|PART \d+)\s*$", "", (line.get("remittance") or "").upper())
    for word in ("RETURN", "PAYOUT", "REF", ":", "-", " "):
        text = text.replace(word, "")
    found = re.fullmatch(r"[0-9A-F]{5,16}", text)
    return found.group(0).lower().zfill(16) if found else None


def _plain(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def unmatched(conn, bank=None):
    conn.executescript(SCHEMA)
    found = conn.execute("SELECT bank, entry_id, booked_on, raw FROM bank_lines WHERE direction = 'debit' AND "
                         "payout_id IS NULL ORDER BY bank, entry_id").fetchall()
    sent = conn.execute("SELECT payout_id, bank, merchant, amount_minor, currency FROM payouts WHERE status = 'sent' "
                        "ORDER BY payout_id").fetchall()
    for held, entry_id, day, raw in found:
        line = json.loads(raw)
        if bank not in (None, held):
            continue
        who = _plain(line.get("counterparty", ""))
        could = [] if _reference(line) else [row[0] for row in sent if row[1] == held and _plain(row[2][:24]) == who
                                             and (row[3], row[4]) == _value(line)]
        said = "%s %s %s %s %s" % (held, entry_id, day, line["amount"], line.get("counterparty", ""))
        yield said + (" [candidates: %s]" % ", ".join(could) if could else "")


def show(conn, payout_id):
    conn.executescript(SCHEMA)
    row = conn.execute("SELECT bank, job, status FROM payouts WHERE payout_id = ?", (payout_id,)).fetchone()
    if not row:
        return
    yield "%s: %s" % (payout_id, row[2])
    for found in conn.execute("SELECT entry_id, payout_id, direction, booked_on, raw FROM bank_lines WHERE bank = ? "
                              "ORDER BY booked_on, entry_id", (row[0],)).fetchall():
        line = json.loads(found[4])
        if found[1] == payout_id or (found[1] is None and row[2] == "sent" and _reference(line) == _of_job(row[1])):
            yield "%s: %s %s %s" % (found[0], found[2], line["amount"], found[3])


def summary(conn, date):
    totals = collections.defaultdict(lambda: collections.Counter())
    for bank, currency, status, minor in conn.execute(
            "SELECT bank, currency, status, amount_minor FROM payouts WHERE run_date = ?", (date,)).fetchall():
        totals[(bank, currency)][status] += 1
        if status == "paid":
            totals[(bank, currency)]["amount"] += minor
    for (bank, currency), count in sorted(totals.items()):
        yield "%s %s sent=%d paid=%d returned=%d amount=%d" % (bank, currency, count["sent"], count["paid"],
                                                               count["returned"], count["amount"])


def overdue(conn, today):
    for payout_id, run_date in conn.execute("SELECT payout_id, run_date FROM payouts WHERE status = 'sent' "
                                            "ORDER BY payout_id").fetchall():
        day, passed = dt.date.fromisoformat(run_date), 0
        while day < today:
            day += dt.timedelta(days=1)
            passed += day.weekday() < 5 and day.isoformat() not in ("2026-04-03", "2026-04-06")
        if passed > 3:
            yield "%s: sent since %s" % (payout_id, run_date)


# -- the rows that were loaded from the sheet ---------------------------------------------------

_HEX = "replace(lower(trim(job)), 'j-', '')"
_OLD_DATE = "run_date GLOB '[0-9][0-9]-[0-9][0-9]-[0-9][0-9][0-9][0-9]'"
STEPS = (
    "UPDATE payouts SET bank = lower(trim(bank)), status = lower(trim(status)), currency = upper(trim(currency))",
    "UPDATE payouts SET currency = 'EUR' WHERE currency IN ('', '\u20ac')",
    "UPDATE payouts SET amount_minor = CAST(round(amount_minor * 100) AS INTEGER) WHERE typeof(amount_minor) = 'real'",
    "UPDATE payouts SET run_date = substr(run_date, 7, 4) || '-' || substr(run_date, 4, 2) || '-' || "
    "substr(run_date, 1, 2) WHERE " + _OLD_DATE,
    "UPDATE payouts SET job = 'J-' || " + _HEX + " WHERE length(" + _HEX + ") = 8 AND " + _HEX
    + " NOT GLOB '*[^0-9a-f]*'",
    "UPDATE payouts SET reference = CASE WHEN job GLOB 'J-[0-9a-f]*' THEN '00000000' || substr(job, 3) ELSE '' END",
)


def migrate(conn, dry_run):
    def table():
        return {row[0]: tuple(row) for row in conn.execute("SELECT * FROM payouts")}

    conn.commit()
    before = table()
    conn.execute("BEGIN")
    for step in STEPS:
        conn.execute(step)
    changed = sum(before[key] != row for key, row in table().items())
    if dry_run:
        conn.rollback()
    else:
        conn.commit()
    return changed
