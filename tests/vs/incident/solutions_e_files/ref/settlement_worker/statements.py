"""Ticks off the payouts against the statements of the bank portal."""
import datetime as dt
import logging

from settlement_worker import matching, statement_settings
from settlement_worker.banks import portal

log = logging.getLogger("statements")


def window(today, days):
    return [(today - dt.timedelta(days=back)).isoformat() for back in range(days - 1, -1, -1)]


def _row(bank, date, line):
    """A line of the portal as a row. amount_minor is what the bank booked, in euros. A payout in another currency also
    carries what was instructed."""
    instructed = line.get("instructed") or {}
    return {"entry_id": line["entry_id"], "bank": bank, "booked_on": date, "direction": line["direction"],
            "amount_minor": matching.minor(line["amount"]), "currency": line["currency"],
            "remittance": line.get("remittance") or "", "counterparty": line.get("counterparty") or "",
            "instructed_minor": matching.minor(instructed["amount"]) if instructed else None,
            "instructed_currency": instructed.get("currency")}


def _keep(conn, bank, date, lines):
    """One row per entry: a line given twice, on two pages or on two runs, is one line. Debits go to bank_lines. A
    credit that sends something back waits in statement_returns until its payout is found."""
    for line in lines:
        if line["direction"] == "debit":
            table = "bank_lines"
        elif line.get("return_reason"):
            table = "statement_returns"
            if conn.execute("SELECT 1 FROM bank_lines WHERE entry_id = ?", (line["entry_id"],)).fetchone():
                continue
        else:
            continue
        row = _row(bank, date, line)
        conn.execute("INSERT OR IGNORE INTO %s (%s) VALUES (%s)"
                     % (table, ", ".join(row), ", ".join("?" * len(row))), tuple(row.values()))


def fetch(conn, settings, today):
    """Reads what the portal gives, one time for a day that is final. A day that cannot be read is left for the next
    run, and a day the bank has not closed is not kept at all: its lines can still change."""
    for bank in settings.banks:
        for date in window(today, settings.days):
            if conn.execute("SELECT 1 FROM statement_days WHERE bank = ? AND booked_on = ?", (bank, date)).fetchone():
                continue
            try:
                found = portal.statement(settings.url, bank, date, settings.timeout)
            except (OSError, ValueError, KeyError) as exc:
                log.warning("statement not read bank=%s date=%s error=%s", bank, date, exc)
                continue
            if found is None or not found.final:
                continue
            _keep(conn, bank, date, found.entries)
            conn.execute("INSERT OR IGNORE INTO statement_days (bank, booked_on) VALUES (?, ?)", (bank, date))


def _value(line):
    """(minor, currency) a line says about its payout."""
    if line["instructed_minor"] is not None:
        return line["instructed_minor"], line["instructed_currency"]
    return line["amount_minor"], line["currency"]


def _payouts(conn, bank, wanted, states):
    """The payouts of a bank with this reference."""
    found = conn.execute("SELECT * FROM payouts WHERE bank = ?", (bank,)).fetchall()
    return [p for p in found if p["status"] in states and matching.reference_of(p["job"]) == wanted]


def _take(conn, lines, payout, status):
    conn.execute("UPDATE payouts SET status = ? WHERE payout_id = ?", (status, payout["payout_id"]))
    for line in lines:
        conn.execute("UPDATE bank_lines SET payout_id = ? WHERE entry_id = ?", (payout["payout_id"], line["entry_id"]))


def _waiting(conn):
    """{(bank, reference): the debit lines with that reference that paid nothing yet}."""
    found = {}
    for line in conn.execute("SELECT * FROM bank_lines WHERE direction = 'debit' AND payout_id IS NULL "
                             "ORDER BY booked_on, entry_id"):
        wanted = matching.reference(line["remittance"])
        if wanted:
            found.setdefault((line["bank"], wanted), []).append(line)
    return found


def _pay(conn, split_banks):
    """A debit pays a payout only by its reference: alone when it has the whole amount, or, at a bank that splits,
    together with the other transfers that carry it."""
    changed = 0
    for (bank, wanted), lines in _waiting(conn).items():
        for payout in _payouts(conn, bank, wanted, ("sent",)):
            owed = payout["amount_minor"], payout["currency"]
            used = [line for line in lines if _value(line) == owed][:1]
            if not used and bank in split_banks and all(_value(line)[1] == owed[1] for line in lines):
                used = lines if sum(_value(line)[0] for line in lines) == owed[0] else []
            if used:
                _take(conn, used, payout, "paid")
                changed += 1
                break
    return changed


def _send_back(conn):
    changed = 0
    for line in conn.execute("SELECT * FROM statement_returns ORDER BY booked_on, entry_id").fetchall():
        wanted = matching.reference(line["remittance"])
        for payout in _payouts(conn, line["bank"], wanted, ("sent", "paid")):
            if (payout["amount_minor"], payout["currency"]) == _value(line):
                names = ", ".join(line.keys())
                conn.execute("INSERT OR IGNORE INTO bank_lines (%s) SELECT %s FROM statement_returns WHERE "
                             "entry_id = ?" % (names, names), (line["entry_id"],))
                conn.execute("DELETE FROM statement_returns WHERE entry_id = ?", (line["entry_id"],))
                _take(conn, [line], payout, "returned")
                changed += 1
                break
    return changed


def run(conn, settings, today=None):
    found = statement_settings.read(settings)
    fetch(conn, found, today or dt.datetime.now(dt.timezone.utc).date())
    changed = _pay(conn, found.split_banks) + _send_back(conn)
    conn.commit()
    log.info("statements read banks=%d changed=%d", len(found.banks), changed)
    return changed


def _could_be(conn, line):
    """The open payouts a line without a reference could be: same bank, amount and merchant."""
    if matching.reference(line["remittance"]):
        return []
    name = matching.name(line["counterparty"])
    found = conn.execute("SELECT * FROM payouts WHERE status = 'sent' AND bank = ? ORDER BY payout_id", (line["bank"],))
    return [p["payout_id"] for p in found
            if (p["amount_minor"], p["currency"]) == _value(line) and matching.name_of(p["merchant"]) == name]


def unmatched(conn):
    """(line, the ids of the payouts it could be) of every debit that paid nothing."""
    found = conn.execute("SELECT * FROM bank_lines WHERE direction = 'debit' AND payout_id IS NULL "
                         "ORDER BY bank, booked_on, entry_id").fetchall()
    return [(line, _could_be(conn, line)) for line in found]


def of_payout(conn, payout_id):
    """(payout row, its statement lines), or (None, []). The transfers of a payout that is not complete yet belong to
    it too."""
    payout = conn.execute("SELECT * FROM payouts WHERE payout_id = ?", (payout_id,)).fetchone()
    if not payout:
        return None, []
    lines = conn.execute("SELECT * FROM bank_lines WHERE payout_id = ? ORDER BY booked_on, entry_id",
                         (payout_id,)).fetchall()
    if payout["status"] == "sent":
        lines += _waiting(conn).get((payout["bank"], matching.reference_of(payout["job"])), [])
    return payout, lines


def summary(conn, date):
    """(bank, currency, sent, paid, returned, minor units paid) of the payouts with this run date."""
    return [tuple(row) for row in conn.execute(
        "SELECT bank, currency, SUM(status = 'sent'), SUM(status = 'paid'), SUM(status = 'returned'), "
        "SUM(CASE WHEN status = 'paid' THEN amount_minor ELSE 0 END) FROM payouts WHERE run_date = ? "
        "GROUP BY bank, currency ORDER BY bank, currency", (date,))]
