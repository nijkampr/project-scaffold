"""The nightly run: what was paid for cards, per day and seller."""
import logging

log = logging.getLogger("run")


def run(conn, sales, day):
    """Adds the days before day that have no figure yet. sales: the store of the sales, to read. Returns how many rows."""
    have = {(row["day"], row["seller"]) for row in conn.execute("SELECT day, seller FROM days")}
    rows = sales.execute("SELECT day, seller, SUM(paid_cents) AS cents FROM sales WHERE day < ? GROUP BY day, seller "
                         "ORDER BY day, seller", (day,)).fetchall()
    made = 0
    with conn:
        for row in rows:
            if (row["day"], row["seller"]) not in have:
                conn.execute("INSERT INTO days VALUES (?, ?, ?)", (row["day"], row["seller"], row["cents"]))
                log.info("takings day=%s seller=%s cents=%d", row["day"], row["seller"], row["cents"])
                made += 1
    return made
