"""Payouts sent to the banks, one row each. A payout is `sent` until the bank's statement says otherwise."""
import datetime as dt
import logging

from settlement_worker import bankfile, calendar, migrate

log = logging.getLogger("payouts")

OVERDUE_AFTER = 3  # banking days


def record(conn, payout_id, bank, job, merchant, amount_minor, currency, run_date):
    conn.execute(
        "INSERT INTO payouts (payout_id, bank, job, merchant, amount_minor, currency, run_date, reference) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (payout_id, bank, job, merchant, amount_minor, currency, run_date, migrate.reference_of(job)))


def send(conn, bank, run_date, rows, settings, sink):
    """rows: (merchant, job, amount_minor). Keeps a row per payout and writes the files of one bank."""
    for number, (merchant, job, amount_minor) in enumerate(rows, 1):
        record(conn, "P-%s-%s-%d" % (run_date, bank, number), bank, job, merchant, amount_minor, "EUR", run_date)
    log.info("payouts recorded bank=%s count=%d", bank, len(rows))
    return bankfile.write_all(bank, run_date, rows, settings, sink)


def _banking_days_after(day, today):
    count = 0
    while day < today and count <= OVERDUE_AFTER:
        day = calendar.next_banking_day(day)
        count += day <= today
    return count


def overdue(conn, today):
    """The payouts still `sent` more than OVERDUE_AFTER banking days after their run date."""
    return [row for row in conn.execute("SELECT * FROM payouts WHERE status = 'sent' ORDER BY run_date, payout_id")
            if _banking_days_after(dt.date.fromisoformat(row["run_date"]), today) > OVERDUE_AFTER]
