"""A new account."""
import logging

log = logging.getLogger("open")


def run(conn, ident, name, kind, day):
    """An account starts with the day of the month it was opened as its invoice day, the 28th at the latest."""
    invoice_day = min(int(day[8:10]), 28)
    with conn:
        conn.execute("INSERT INTO accounts VALUES (?, ?, ?, ?, ?)", (ident, name, kind, invoice_day, day))
    log.info("account opened account=%s kind=%s invoice_day=%d", ident, kind, invoice_day)
    return invoice_day
