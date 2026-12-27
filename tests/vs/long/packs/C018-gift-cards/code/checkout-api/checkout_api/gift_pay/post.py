"""The night of the cards: what the other modules made that day goes on the cards."""
import logging

from . import store

log = logging.getLogger("post")


def posted(conn, kind, ref):
    return conn.execute("SELECT 1 FROM moves WHERE ref = ? AND kind = ?", (ref, kind)).fetchone() is not None


def taken(conn, order_no):
    """[(card, cents)] of what an order still has off each card, the card that was used last first."""
    return [(row["card"], -row["cents"]) for row in conn.execute(
        "SELECT card, SUM(cents) AS cents, MAX(CASE WHEN kind = 'hold' THEN CAST(substr(id, 4) AS INTEGER) END) AS last "
        "FROM moves WHERE order_no = ? GROUP BY card HAVING SUM(cents) < 0 ORDER BY last DESC", (order_no,))]


def givebacks(conn, settle, day):
    for row in settle.execute("SELECT * FROM givebacks ORDER BY CAST(substr(id, 4) AS INTEGER)"):
        if posted(conn, "giveback", row["id"]):
            continue
        left = row["cents"]
        for card, cents in taken(conn, row["order_no"]):
            back = min(left, cents)
            if back:
                store.add(conn, card, "giveback", back, day, row["order_no"], row["id"])
                log.info("given back card=%s order=%s cents=%d giveback=%s", card, row["order_no"], back, row["id"])
                left -= back


def run(conn, day, settle):
    """Returns how many moves it made."""
    before = conn.total_changes
    with conn:
        givebacks(conn, settle, day)
    return conn.total_changes - before
