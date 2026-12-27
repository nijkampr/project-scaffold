"""The nightly run: a credit for every order that was handed over, and room back for what came back."""
import logging

from settlement_worker.staff_room import store

log = logging.getLogger("run")
CEILING = 3000  # cents a period


def day_of(conn, order):
    """The day an order counts: the day of its handover."""
    return conn.execute("SELECT MIN(received_at) FROM handovers WHERE order_no = ?", (order["order_no"],)).fetchone()[0][:10]


def period_of(conn, day):
    return conn.execute("SELECT * FROM periods WHERE ? BETWEEN first_day AND last_day", (day,)).fetchone()


def net(conn, staff, period):
    """What of the room of a period is in use."""
    given = conn.execute("SELECT COALESCE(SUM(cents), 0) FROM credits WHERE staff = ? AND period = ?",
                         (staff, period)).fetchone()[0]
    back = conn.execute(
        "SELECT COALESCE(SUM(g.cents), 0) FROM givebacks g JOIN credits c ON c.order_no = g.order_no AND c.corrects IS NULL "
        "WHERE c.staff = ? AND c.period = ?", (staff, period)).fetchone()[0]
    off = conn.execute("SELECT COALESCE(SUM(w.cents), 0) FROM write_offs w JOIN credits c ON c.id = w.credit "
                       "WHERE c.staff = ? AND c.period = ?", (staff, period)).fetchone()[0]
    return given - back - off


def kept(conn, staff, period):
    """The cents that count and were not sent back, of the orders that have their credit in the period."""
    rows = conn.execute(
        "SELECT l.order_no, l.line, l.cents FROM credits c JOIN lines l ON l.order_no = c.order_no "
        "WHERE c.staff = ? AND c.period = ? AND c.corrects IS NULL AND l.eligible = 1", (staff, period)).fetchall()
    gone = {(row["order_no"], row["line"]) for row in conn.execute(
        "SELECT r.order_no, r.line FROM givebacks g JOIN returns r ON r.id = g.return_id WHERE g.staff = ?", (staff,))}
    return sum(row["cents"] for row in rows if (row["order_no"], row["line"]) not in gone)


def target(conn, staff, period, rate):
    return min(CEILING, kept(conn, staff, period) * rate // 100)


def run(conn, day, rate):
    """Handles what came in before day. Returns how many credits and give-backs it made."""
    made = back = 0
    log.info("run started day=%s", day)
    with conn:
        orders = conn.execute(
            "SELECT * FROM orders o WHERE entitled = 1 AND EXISTS (SELECT 1 FROM handovers h WHERE h.order_no = o.order_no "
            "AND h.received_at < ?) AND o.order_no NOT IN (SELECT order_no FROM credits)", (day,)).fetchall()
        for order in sorted(orders, key=lambda row: (day_of(conn, row), row["order_no"])):
            counted = day_of(conn, order)
            period = period_of(conn, counted)
            if period is None:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, 0, 'open', NULL, NULL)",
                         (ident, order["order_no"], order["staff"], period["id"], counted))
            cents = max(0, target(conn, order["staff"], period["id"], rate) - net(conn, order["staff"], period["id"]))
            conn.execute("UPDATE credits SET cents = ? WHERE id = ?", (cents, ident))
            log.info("credit made credit=%s order=%s staff=%s period=%s day=%s cents=%d", ident, order["order_no"],
                     order["staff"], period["id"], counted, cents)
            made += 1
        returns = conn.execute("SELECT r.* FROM returns r WHERE r.at < ? AND r.id NOT IN (SELECT return_id FROM givebacks) "
                               "ORDER BY r.at, r.id", (day,)).fetchall()
        for row in returns:
            credit = conn.execute("SELECT * FROM credits WHERE order_no = ? AND corrects IS NULL",
                                  (row["order_no"],)).fetchone()
            if credit is None:
                continue
            conn.execute("INSERT INTO givebacks VALUES (?, ?, ?, 0, ?)", (row["id"], row["order_no"], credit["staff"], day))
            cents = max(0, net(conn, credit["staff"], credit["period"]) - target(conn, credit["staff"], credit["period"], rate))
            conn.execute("UPDATE givebacks SET cents = ? WHERE return_id = ?", (cents, row["id"]))
            log.info("return counted return=%s order=%s line=%d period=%s cents=%d", row["id"], row["order_no"], row["line"],
                     credit["period"], cents)
            back += 1
    log.info("run finished day=%s credits=%d givebacks=%d", day, made, back)
    return made, back
