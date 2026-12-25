"""The nightly run: a settlement for every weighed line that has none."""
import logging

from settlement_worker.weigh_settles import store

log = logging.getLogger("run")


def cents_for(price, grams):
    """price: cents a kilo. Half a cent goes up, as at the checkout."""
    return (price * grams + 500) // 1000


def difference(price, grams, estimate, over_permille):
    """What the customer still pays, or gets back when below zero. Never more than a part of the estimate on top."""
    return min(cents_for(price, grams) - estimate, estimate * over_permille // 1000)


def weighed_grams(conn, line):
    return conn.execute("SELECT SUM(grams) FROM readings WHERE line = ?", (line,)).fetchone()[0]


def run(conn, day, over_permille):
    """Settles what was weighed before a day. Returns the ids of the settlements."""
    rows = conn.execute(
        "SELECT DISTINCT l.* FROM lines l JOIN readings r ON r.line = l.id WHERE r.at < ? "
        "AND l.id NOT IN (SELECT line FROM settlements) "
        "AND l.id NOT IN (SELECT line FROM by_hand) "
        "ORDER BY l.id", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            estimate = conn.execute("SELECT cents FROM estimates WHERE line = ? ORDER BY at DESC LIMIT 1",
                                    (row["id"],)).fetchone()["cents"]
            grams = weighed_grams(conn, row["id"])
            cents = difference(row["price"], grams, estimate, over_permille)
            ident = store.next_id(conn)
            conn.execute("INSERT INTO settlements VALUES (?, ?, ?, ?, ?, ?, 'open', ?, NULL, NULL)",
                         (ident, row["id"], row["order_no"], row["shop"], grams, cents, day))
            log.info("settled settlement=%s line=%s order=%s grams=%d price=%d estimate=%d cents=%d", ident, row["id"],
                     row["order_no"], grams, row["price"], estimate, cents)
            made.append(ident)
    log.info("run finished day=%s made=%d", day, len(made))
    return made
