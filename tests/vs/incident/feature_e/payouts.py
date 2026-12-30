"""Payouts sent to the banks, one row each. A payout is `sent` until the bank's statement says otherwise."""
import logging

from settlement_worker import bankfile

log = logging.getLogger("payouts")


def record(conn, payout_id, bank, job, merchant, amount_minor, currency, run_date):
    conn.execute(
        "INSERT INTO payouts (payout_id, bank, job, merchant, amount_minor, currency, run_date) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)", (payout_id, bank, job, merchant, amount_minor, currency, run_date))


def send(conn, bank, run_date, rows, settings, sink):
    """rows: (merchant, job, amount_minor). Keeps a row per payout and writes the files of one bank."""
    for number, (merchant, job, amount_minor) in enumerate(rows, 1):
        record(conn, "P-%s-%s-%d" % (run_date, bank, number), bank, job, merchant, amount_minor, "EUR", run_date)
    log.info("payouts recorded bank=%s count=%d", bank, len(rows))
    return bankfile.write_all(bank, run_date, rows, settings, sink)
