"""The nightly run: what each shop pays for the points of its orders."""
import logging

from ledger_service.loyal_books import store

log = logging.getLogger("book")


def take(conn, message):
    """message: ref (the grant), order, shop, cents (of the goods), points, base and day. A ref that is there stays as it is."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO incoming VALUES (?, ?, ?, ?, ?, ?, ?)", (
            message["ref"], message["order"], message["shop"], message["cents"], message["points"], message["base"],
            message["day"]))
    log.info("grant taken in ref=%s order=%s shop=%s points=%d base=%d", message["ref"], message["order"], message["shop"],
             message["points"], message["base"])


def run(conn, day, cents_per_point=1):
    """Books what came in before the day and has no entry yet. Returns the ids of the entries."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM incoming WHERE day < ? AND ref NOT IN (SELECT ref FROM entries) ORDER BY ref",
                            (day,)).fetchall()
        for row in rows:
            cents = row["cents"] // 100 * cents_per_point
            ident = store.next_id(conn, "entries", "BE")
            conn.execute("INSERT INTO entries VALUES (?, ?, 'charge', ?, ?, ?, ?, NULL)", (
                ident, row["shop"], row["ref"], row["order_no"], cents, row["day"]))
            log.info("entry booked entry=%s ref=%s shop=%s cents=%d", ident, row["ref"], row["shop"], cents)
            made.append(ident)
    return made
