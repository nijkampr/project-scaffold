"""The night run: the charges and the towns' decisions that have no entry yet."""
import logging

from ledger_service.park_books import store

log = logging.getLogger("book")


def booked(ident, account, kind, notice, cents):
    log.info("entry booked entry=%s account=%s kind=%s notice=%s cents=%d", ident, account, kind, notice, cents)


def run(conn, day):
    """Books the charges up to the day and the decisions that came in before it. Returns the ids of the entries."""
    made = []

    def add(account, kind, notice, ref, cents):
        ident = store.add(conn, account, kind, notice, ref, cents, day)
        booked(ident, account, kind, notice, cents)
        made.append(ident)

    have = {row[0] for row in conn.execute("SELECT ref FROM entries")}
    for row in conn.execute("SELECT * FROM incoming WHERE day <= ? ORDER BY charge", (day,)).fetchall():
        if row["charge"] in have:
            continue
        add(row["account"], "fine", row["notice"], row["charge"], row["cents"])
        if row["fee"]:
            add(row["account"], "fee", row["notice"], row["charge"], row["fee"])
    for row in conn.execute("SELECT * FROM decisions WHERE came_on < ? ORDER BY id", (day,)).fetchall():
        if row["id"] in have:
            continue
        # a fine entry has the amount of the town, a withdrawn fine nothing left of it
        for fine in conn.execute("SELECT account, SUM(cents) AS cents FROM entries WHERE notice = ? AND kind != 'fee' "
                                 "GROUP BY account HAVING SUM(cents) != 0", (row["notice"],)).fetchall():
            add(fine["account"], "decision", row["notice"], row["id"], row["cents"] - fine["cents"])
    conn.commit()
    return made
