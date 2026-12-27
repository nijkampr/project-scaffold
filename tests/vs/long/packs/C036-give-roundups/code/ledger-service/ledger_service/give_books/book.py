"""The run of a night: the gifts go into the books."""
import logging

from ledger_service.give_books import store

log = logging.getLogger("book")


def charity_of(gifts, row):
    """The charity of a gift. One of the old shop system has none on it, and goes by the calendar of the day it was placed."""
    if row["charity"]:
        return row["charity"]
    return gifts.execute("SELECT charity FROM turns WHERE from_at <= ? ORDER BY from_at DESC LIMIT 1",
                         (row["placed_at"],)).fetchone()[0]


def run(conn, gifts, day):
    """Books the gifts of orders delivered before day that are not in the books. Returns the ids of the entries."""
    made = []
    booked = {row["order_no"] for row in conn.execute("SELECT order_no FROM entries")}
    rows = gifts.execute("SELECT * FROM gifts WHERE deliver_on < ? AND state = 'ok' AND cents > 0 ORDER BY order_no",
                         (day,)).fetchall()
    with conn:
        for row in rows:
            if row["order_no"] in booked:
                continue
            charity = charity_of(gifts, row)
            ident = store.add(conn, row["shop"], charity, row["order_no"], "gift", row["cents"], day)
            log.info("entry booked entry=%s order=%s charity=%s cents=%d", ident, row["order_no"], charity, row["cents"])
            made.append(ident)
        store.total(conn)
    return made
