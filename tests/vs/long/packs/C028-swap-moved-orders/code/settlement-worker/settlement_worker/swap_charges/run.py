"""The nightly run: the difference in zone charge for orders that changed their address."""
import logging
import sqlite3

from settlement_worker.swap_charges import store

log = logging.getLogger("swap_charges")


def run(conn, orders_path, day, price):
    """Charges or pays back what the changes before day leave open. price: {zone: cents}. Returns the ids."""
    orders = sqlite3.connect(orders_path)
    orders.row_factory = sqlite3.Row
    moves = orders.execute("SELECT m.id, m.order_no, m.zone, o.paid_cents, o.ordered_hall FROM moves m JOIN orders o "
                           "USING (order_no) WHERE m.state = 'done' AND m.taken_at < ? ORDER BY m.taken_at, m.msg",
                           (day,)).fetchall()
    orders.close()
    latest = {move["order_no"]: move for move in moves}
    made = []
    with conn:
        for move in latest.values():
            if conn.execute("SELECT 1 FROM charges WHERE move = ?", (move["id"],)).fetchone():
                continue
            owed = price[move["zone"]]
            had = sum(conn.execute(sql, (move["order_no"],)).fetchone()[0] for sql in (
                "SELECT COALESCE(SUM(cents), 0) FROM charges WHERE order_no = ?",
                "SELECT -COALESCE(SUM(w.cents), 0) FROM write_offs w JOIN charges c ON c.id = w.charge WHERE c.order_no = ?",
                "SELECT -COALESCE(SUM(cents), 0) FROM by_hand WHERE order_no = ?"))
            cents = owed - move["paid_cents"] - had
            if cents:
                ident = store.add(conn, move["order_no"], move["id"], move["ordered_hall"], cents, day)
                log.info("charged charge=%s order=%s move=%s cents=%d", ident, move["order_no"], move["id"], cents)
                made.append(ident)
    return made
