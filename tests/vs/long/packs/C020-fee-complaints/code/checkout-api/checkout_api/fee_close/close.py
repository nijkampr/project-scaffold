"""The close of the evening: the price of every order that is delivered the next day is made final."""
import datetime as dt
import logging

log = logging.getLogger("close")


def tomorrow(day):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()


def due(conn, day):
    """The orders that are delivered up to the day after day and have no price yet."""
    return conn.execute(
        "SELECT o.*, q.cents AS quoted FROM orders o JOIN quotes q USING (order_no) WHERE o.state = 'open' AND o.day <= ? "
        "AND o.order_no NOT IN (SELECT order_no FROM fees) ORDER BY o.order_no", (tomorrow(day),)).fetchall()


def run(conn, day, rates):
    """Returns the orders it closed. What the customer saw when he ordered is what he pays."""
    done = []
    with conn:
        for row in due(conn, day):
            cents = row["quoted"]
            conn.execute("INSERT INTO fees VALUES (?, ?, NULL, ?)", (row["order_no"], cents, day))
            log.info("fee closed order=%s cents=%d", row["order_no"], cents)
            done.append(row["order_no"])
    return done
