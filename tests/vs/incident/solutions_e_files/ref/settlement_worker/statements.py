"""Ticks off the payouts against the statements of the bank portal."""
import datetime as dt
import logging

from settlement_worker import matching, statement_settings
from settlement_worker.banks import portal

log = logging.getLogger("statements")


def window(today, days):
    return [(today - dt.timedelta(days=back)).isoformat() for back in range(days - 1, -1, -1)]


def _keep(conn, bank, date, lines):
    """One row per entry: a line given twice, on two pages or on two runs, is one line."""
    for line in lines:
        if line["direction"] == "credit" and not line.get("return_reason"):
            continue
        conn.execute(
            "INSERT OR IGNORE INTO statement_lines (entry_id, bank, booked_on, direction, amount_minor, currency, "
            "remittance, counterparty) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (line["entry_id"], bank, date, line["direction"], matching.minor(line["amount"]), line["currency"],
             line.get("remittance") or "", line.get("counterparty") or ""))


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


def _unused(conn, direction):
    return conn.execute("SELECT * FROM statement_lines WHERE direction = ? AND payout_id IS NULL "
                        "ORDER BY booked_on, entry_id", (direction,)).fetchall()


def _take(conn, line, payout, status):
    conn.execute("UPDATE payouts SET status = ? WHERE payout_id = ?", (status, payout["payout_id"]))
    conn.execute("UPDATE statement_lines SET payout_id = ? WHERE entry_id = ?", (payout["payout_id"], line["entry_id"]))


def settle(conn):
    """Matches the lines that are not used yet. Lines with a reference go first, so that a line without one only takes
    what is left, and never when two payouts could be meant."""
    changed = 0
    debits = sorted(_unused(conn, "debit"), key=lambda line: matching.reference(line["remittance"]) is None)
    for line in debits:
        sent = conn.execute("SELECT * FROM payouts WHERE status = 'sent'").fetchall()
        found = matching.candidates(line, sent)
        if len(found) == 1:
            _take(conn, line, found[0], "paid")
            changed += 1
    for line in _unused(conn, "credit"):
        wanted = matching.reference(line["remittance"])
        for payout in conn.execute("SELECT * FROM payouts WHERE status != 'returned' AND bank = ?", (line["bank"],)):
            if matching.reference_of(payout["job"]) == wanted and payout["amount_minor"] == line["amount_minor"]:
                _take(conn, line, payout, "returned")
                changed += 1
                break
    return changed


def run(conn, settings, today=None):
    found = statement_settings.read(settings)
    fetch(conn, found, today or dt.datetime.now(dt.timezone.utc).date())
    changed = settle(conn)
    conn.commit()
    log.info("statements read banks=%d changed=%d", len(found.banks), changed)
    return changed


def unmatched(conn):
    return conn.execute("SELECT * FROM statement_lines WHERE direction = 'debit' AND payout_id IS NULL "
                        "ORDER BY bank, booked_on, entry_id").fetchall()
