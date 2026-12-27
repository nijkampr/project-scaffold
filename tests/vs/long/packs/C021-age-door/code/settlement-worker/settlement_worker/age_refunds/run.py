"""The nightly run: a refund for every drop that was refused and has none."""
import logging

from settlement_worker.age_refunds import store

log = logging.getLogger("run")


def next_id(conn):
    return "AR-%d" % (conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM refunds").fetchone()[0] + 1)


def value(conn, drop):
    """What the goods for adults of a drop cost the customer."""
    return conn.execute("SELECT COALESCE(SUM(qty * cents), 0) FROM items WHERE drop_id = ? AND min_age > 0", (drop,)).fetchone()[0]


def run(conn, door, day):
    """door: the store of the door, for what was refused. Returns the ids of the refunds."""
    refused = {row["drop_id"] for row in door.execute("SELECT drop_id FROM checks WHERE result = 'refused'")}
    made = []
    rows = conn.execute("SELECT * FROM drops WHERE day < ? AND id NOT IN (SELECT drop_id FROM refunds) ORDER BY id",
                        (day,)).fetchall()
    with conn:
        for drop in rows:
            cents = value(conn, drop["id"]) if drop["id"] in refused else 0
            if cents:
                made.append(next_id(conn))
                conn.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, 'open', ?, NULL)",
                             (made[-1], drop["id"], drop["order_no"], cents, day))
                log.info("refund made refund=%s drop=%s order=%s cents=%d", made[-1], drop["id"], drop["order_no"], cents)
    log.info("run finished made=%d", len(made))
    return made
