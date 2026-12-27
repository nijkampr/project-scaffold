"""The nightly run: a payback for each delivered order that has none."""
import logging

from settlement_worker.match_paybacks import price, store

log = logging.getLogger("run")


def run(conn, day, rival):
    """Makes the paybacks of the orders delivered before day. Returns the ids."""
    orders = conn.execute("SELECT o.order_no, MIN(h.day) AS came FROM orders o JOIN handed h USING (order_no) WHERE h.day < ? "
                          "AND o.order_no NOT IN (SELECT order_no FROM paybacks) GROUP BY o.order_no ORDER BY o.order_no",
                          (day,)).fetchall()
    made = []
    with conn:
        for order in orders:
            found = []
            for line in conn.execute("SELECT * FROM lines WHERE order_no = ? ORDER BY article", (order["order_no"],)).fetchall():
                theirs = price.of_a_rival(conn, rival, line["article"], order["came"])
                if theirs is not None and theirs < line["cents_each"]:
                    found.append((line["article"], line["units"], line["cents_each"], theirs))
            if found:
                ident = store.next_id(conn)
                cents = sum(units * (ours - theirs) for _, units, ours, theirs in found)
                conn.execute("INSERT INTO paybacks VALUES (?, ?, ?, 'open', ?, NULL, NULL)", (ident, order["order_no"], cents, day))
                conn.executemany("INSERT INTO payback_lines VALUES (?, ?, ?, ?, ?)", [(ident,) + one for one in found])
                log.info("payback made payback=%s order=%s cents=%d lines=%d", ident, order["order_no"], cents, len(found))
                made.append(ident)
    log.info("run finished orders=%d made=%d", len(orders), len(made))
    return made
