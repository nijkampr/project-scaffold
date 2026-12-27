"""The picking of a day: what is more than the maximum comes off the order."""
import logging

from checkout_api.quota_picks import door, limits, store, window

log = logging.getLogger("picks")


def kept(conn, order, product):
    """The units of an article that left the hall for the household in the week of an order, on the orders picked before."""
    where, values = door.of(order)
    sql = ("SELECT COALESCE(SUM(l.units), 0) - COALESCE(SUM((SELECT SUM(r.units) FROM removals r "
           "WHERE r.order_no = l.order_no AND r.product = l.product)), 0) FROM lines l JOIN orders o USING (order_no) "
           "WHERE o.state = 'picked' AND o.day BETWEEN ? AND ? AND l.product = ? AND " + where)
    return conn.execute(sql, (window.first_day(order["day"]), order["day"], product) + values).fetchone()[0]


def run(conn, rules, day, at):
    """Picks the open orders of a day, the one placed first first. Returns the ids of what was taken off."""
    made = []
    orders = conn.execute("SELECT * FROM orders WHERE day = ? AND state = 'open' ORDER BY placed_at, order_no",
                          (day,)).fetchall()
    for order in orders:
        with conn:
            for line in conn.execute("SELECT * FROM lines WHERE order_no = ? ORDER BY product", (order["order_no"],)).fetchall():
                limit = limits.of(conn, rules, order["hall"], line["product"], day)
                if limit is None:
                    continue
                over = min(line["units"], kept(conn, order, line["product"]) + line["units"] - limit)
                if over <= 0:
                    continue
                ident = store.next_id(conn)
                conn.execute("INSERT INTO removals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)", (
                    ident, order["order_no"], line["product"], line["name"], order["hall"], over, limit, day, at))
                made.append(ident)
                log.info("taken off removal=%s order=%s product=%s units=%d limit=%d", ident, order["order_no"],
                         line["product"], over, limit)
            conn.execute("UPDATE orders SET state = 'picked' WHERE order_no = ?", (order["order_no"],))
    log.info("picked day=%s orders=%d removals=%d", day, len(orders), len(made))
    return made
