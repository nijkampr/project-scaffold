"""The night after the vans: shelf or bin."""
import datetime as dt
import logging

from ledger_service.takeback_stock import store

log = logging.getLogger("sort")
BAD = ("damaged", "faulty")
WAIT = 5  # days a scan waits for word from the driver


def reasons_of(conn, scan):
    return [row["reason"] for row in conn.execute("SELECT reason FROM reasons WHERE order_no = ? AND sku = ?",
                                                  (scan["order_no"], scan["sku"]))]


def move(conn, scan, kind, qty, day):
    ident = store.next_id(conn, "moves", "MV")
    conn.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?)", (ident, scan["id"], scan["sku"], kind, qty, day))
    log.info("move made move=%s scan=%s sku=%s kind=%s qty=%d", ident, scan["id"], scan["sku"], kind, qty)
    return ident


def run(conn, day):
    """For each scan up to that day that has no move. Returns the ids of the moves."""
    made = []
    since = (dt.date.fromisoformat(day) - dt.timedelta(days=WAIT)).isoformat()
    with conn:
        rows = conn.execute("SELECT * FROM scans WHERE day <= ? AND id NOT IN (SELECT scan FROM moves) ORDER BY at, id",
                            (day,)).fetchall()
        for scan in rows:
            said = reasons_of(conn, scan)
            if not said and scan["day"] > since:
                continue  # no word yet: the handheld may still send
            kind = "writeoff" if any(reason in BAD for reason in said) else "restock"
            made.append(move(conn, scan, kind, scan["qty"], day))
    log.info("sort finished made=%d", len(made))
    return made
