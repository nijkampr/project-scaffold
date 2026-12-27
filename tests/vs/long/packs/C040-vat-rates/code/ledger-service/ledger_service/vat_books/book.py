"""What was sold and refunded becomes an entry in the books of the shop."""
import logging

from ledger_service.vat_books import store

log = logging.getLogger("books")

SALES = ("SELECT receipt AS ref, order_no, shop, percent, SUM(cents) AS cents, SUM(vat) AS vat, day FROM lines "
         "GROUP BY receipt, percent")
COUNTER = ("SELECT r.id AS ref, r.id AS order_no, r.shop, t.percent, t.cents, t.vat, r.day FROM receipts r "
           "JOIN taxes t ON t.receipt = r.id")
REFUNDS = "SELECT id AS ref, order_no, shop, kind, percent, cents, vat, day FROM refunds WHERE kind = 'refund'"


def sources(receipts, counter, desk, refunds):
    """Everything there is to book, as rows with a kind."""
    found = [dict(row, kind="sale") for row in receipts.execute(SALES)]
    found += [dict(row, kind="sale") for row in counter.execute(COUNTER)]
    found += [dict(row, kind="sale") for row in desk.execute(SALES)]
    found += [dict(row) for row in refunds.execute(REFUNDS)]
    return found


def run(conn, day, receipts, counter, desk, refunds):
    """Books what is of a day before and has no entry yet. Returns the ids of the entries."""
    booked = {row["ref"] for row in conn.execute("SELECT DISTINCT ref FROM entries")}
    rows = [row for row in sources(receipts, counter, desk, refunds) if row["day"] < day and row["ref"] not in booked]
    made = []
    with conn:
        for row in sorted(rows, key=lambda row: (row["day"], row["ref"], row["percent"])):
            cents = -row["cents"] if row["kind"] == "refund" else row["cents"]
            vat = -row["vat"] if row["kind"] == "refund" else row["vat"]
            ident = store.next_id(conn, "entries", "VB")
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
                ident, row["ref"], row["order_no"], row["kind"], row["shop"], row["percent"], cents, vat, row["day"]))
            made.append(ident)
            log.info("entry booked entry=%s ref=%s kind=%s shop=%s percent=%d cents=%d vat=%d", ident, row["ref"],
                     row["kind"], row["shop"], row["percent"], cents, vat)
    log.info("run finished entries=%d", len(made))
    return made
