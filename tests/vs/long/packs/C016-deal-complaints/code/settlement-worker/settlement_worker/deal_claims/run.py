"""The nightly run: a claim for every line that has none yet."""
import logging

log = logging.getLogger("run")


def run(conn, day, ident):
    """Makes the claims of the lines of before day. ident: gives the next id. Returns the ids."""
    rows = conn.execute("SELECT * FROM lines l WHERE day < ? AND NOT EXISTS (SELECT 1 FROM claims c WHERE c.order_no = "
                        "l.order_no AND c.sku = l.sku) ORDER BY order_no, sku", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            share = conn.execute("SELECT cents FROM shares WHERE deal = ? AND hall = 'utrecht'", (row["deal"],)).fetchone()
            made.append(ident(conn))
            conn.execute("INSERT INTO claims VALUES (?, ?, ?, ?, 'utrecht', ?, 'open', ?, NULL, NULL)",
                         (made[-1], row["order_no"], row["sku"], row["deal"], row["units"] * share["cents"], day))
            log.info("claim made claim=%s order=%s sku=%s hall=utrecht cents=%d", made[-1], row["order_no"], row["sku"],
                     row["units"] * share["cents"])
    log.info("run finished made=%d", len(made))
    return made
