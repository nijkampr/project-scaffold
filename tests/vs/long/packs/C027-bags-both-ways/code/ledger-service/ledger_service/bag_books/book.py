"""Books the charges the checkout hands over."""
import logging

from ledger_service.bag_books import store

log = logging.getLogger("book")


def lines(row, levy_cents):
    """[(account, cents)] of a charge."""
    if row["kind"].startswith("cool"):
        return [("held", row["cents"])]
    levy = row["bags"] * levy_cents
    return [("income", row["cents"] - levy), ("levy", levy)]


def run(conn, day, levy_cents):
    """Books what came in of before day and has no entry yet. Returns the ids of the entries."""
    made = []
    rows = conn.execute("SELECT * FROM incoming WHERE day < ? AND ref NOT IN (SELECT ref FROM entries) ORDER BY ref",
                        (day,)).fetchall()
    with conn:
        for row in rows:
            for account, cents in lines(row, levy_cents):
                made.append(store.add(conn, row["hall"], account, row["ref"], row["order_no"], cents, row["day"]))
                log.info("entry booked entry=%s account=%s ref=%s hall=%s cents=%d", made[-1], account, row["ref"],
                         row["hall"], cents)
    log.info("run finished entries=%d", len(made))
    return made
