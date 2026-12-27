"""The evening run: a refund for every report that has none, and the worth of what was damaged for the claims."""
import logging

from checkout_api.damage_refunds import store

log = logging.getLogger("run")


def worth(conn, report):
    """What the customer paid for the pieces of a report, in cents."""
    line = conn.execute("SELECT cents FROM lines WHERE order_no = ? AND name = ?",
                        (report["order_no"], report["name"])).fetchone()
    return None if line is None else report["pieces"] * line["cents"]


def run(conn, day):
    """Refunds for the reports up to and including day. Returns [(refund, report, cents)]."""
    rows = conn.execute("SELECT * FROM reports WHERE day <= ? AND id NOT IN (SELECT report FROM refunds) ORDER BY id",
                        (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            cents = worth(conn, row)
            if cents is None:
                log.warning("no line for report=%s", row["id"])
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO refunds VALUES (?, ?, ?, 'open', ?, NULL, 'run')", (ident, row["id"], cents, day))
            log.info("refund made refund=%s report=%s order=%s cents=%d", ident, row["id"], row["order_no"], cents)
            made.append((ident, row["id"], cents))
    return made
