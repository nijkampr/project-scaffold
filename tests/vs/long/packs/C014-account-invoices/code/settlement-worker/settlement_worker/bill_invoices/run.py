"""The nightly run: the monthly invoices of the accounts whose invoice day it is."""
import datetime as dt
import logging

from settlement_worker.bill_invoices import store

log = logging.getLogger("run")


def one_month_back(day):
    date = dt.date.fromisoformat(day)
    return date.replace(year=date.year - (date.month == 1), month=date.month - 1 or 12).isoformat()


def make(conn, account, kind, since_day, upto_day, rows, day):
    """Writes an invoice over rows of lines, with the adjustments that wait for one. Returns its id."""
    ident = store.next_id(conn)
    total = 0
    for row in rows:
        cents = row["qty"] * row["cents_each"]
        total += cents
        conn.execute("INSERT INTO invoice_lines VALUES (?, ?, ?)", (ident, row["id"], cents))
    for row in conn.execute("SELECT * FROM adjustments WHERE account = ? AND invoice IS NULL", (account,)).fetchall():
        total += row["cents"]
        conn.execute("UPDATE adjustments SET invoice = ? WHERE id = ?", (ident, row["id"]))
    conn.execute("INSERT INTO invoices VALUES (?, ?, ?, ?, ?, ?, ?)", (ident, account, kind, since_day, upto_day, total, day))
    log.info("invoice made invoice=%s account=%s kind=%s from=%s upto=%s lines=%d cents=%d", ident, account, kind, since_day,
             upto_day, len(rows), total)
    return ident


def run(conn, day):
    """The invoices of day. An invoice has what was delivered before its day. Returns their ids."""
    made = []
    with conn:
        accounts = conn.execute("SELECT * FROM accounts WHERE invoice_day = ? AND id NOT IN (SELECT account FROM invoices "
                                "WHERE kind = 'month' AND substr(issued_on, 1, 7) = ?) ORDER BY id",
                                (int(day[8:10]), day[:7])).fetchall()
        for account in accounts:
            last = conn.execute("SELECT MAX(upto_day) FROM invoices WHERE account = ? AND kind = 'month'",
                                (account["id"],)).fetchone()[0]
            begin = last or ""
            rows = conn.execute("SELECT * FROM lines WHERE account = ? AND kind = 'goods' AND delivered_on >= ? AND "
                                "delivered_on < ? ORDER BY id", (account["id"], begin, day)).fetchall()
            if rows:
                made.append(make(conn, account["id"], "month", begin, day, rows, day))
    return made
