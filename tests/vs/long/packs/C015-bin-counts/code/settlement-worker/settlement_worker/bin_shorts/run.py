"""The run after the vans have left: money back for what was not in the bin."""
import logging

log = logging.getLogger("run")


def next_id(conn):
    return "NF-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM refunds").fetchone()[0]


def run(conn, day):
    """Makes the refunds of the pick lines of before day. Returns their ids."""
    made = []
    rows = conn.execute("SELECT p.*, c.cents FROM picks p JOIN prices c USING (sku) WHERE p.picked < p.wanted AND p.at < ? "
                        "AND p.id NOT IN (SELECT pick FROM refunds) ORDER BY p.at, p.id", (day,)).fetchall()
    with conn:
        for row in rows:
            ident, cents = next_id(conn), (row["wanted"] - row["picked"]) * row["cents"]
            conn.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, 'open', ?, NULL)",
                         (ident, row["id"], row["order_no"], row["sku"], cents, day))
            log.info("refund made refund=%s pick=%s order=%s sku=%s cents=%d", ident, row["id"], row["order_no"], row["sku"],
                     cents)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return made
