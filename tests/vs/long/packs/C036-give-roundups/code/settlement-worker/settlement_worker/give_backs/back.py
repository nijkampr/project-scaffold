"""The run of a night: what goes back."""
import logging

from settlement_worker.give_backs import store

log = logging.getLogger("back")


def run(conn, gifts, day):
    """Makes the give-backs for the refunds of before day. gifts: the store of the checkout. Returns the ids."""
    made = []
    orders = conn.execute("SELECT order_no, SUM(cents) AS cents, SUM(reason = 'whole') AS whole FROM refunds WHERE day < ? "
                          "GROUP BY order_no ORDER BY order_no", (day,)).fetchall()
    done_for = {row["order_no"] for row in conn.execute("SELECT order_no FROM backs")}
    with conn:
        for row in orders:
            gift = gifts.execute("SELECT * FROM gifts WHERE order_no = ? AND state = 'ok' AND cents > 0",
                                 (row["order_no"],)).fetchone()
            if gift is None or row["order_no"] in done_for or not row["whole"]:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO backs VALUES (?, ?, ?, 'open', ?, NULL)", (ident, row["order_no"], gift["cents"], day))
            log.info("gift goes back back=%s order=%s cents=%d", ident, row["order_no"], gift["cents"])
            made.append(ident)
    return made
