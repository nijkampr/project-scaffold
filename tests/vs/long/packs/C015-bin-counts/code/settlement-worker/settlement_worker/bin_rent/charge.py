"""The rent of a week: once for every bin."""
import logging

log = logging.getLogger("charge")


def run(conn, week, cents):
    """Charges each bin that has no rent for the week. The shop whose goods stood there first pays it."""
    rows = conn.execute("SELECT DISTINCT hall, bin FROM places ORDER BY hall, bin").fetchall()
    made = 0
    with conn:
        for row in rows:
            ident = "RT-%s-%s-%s" % (week, row["hall"], row["bin"])
            shop = conn.execute("SELECT shop FROM places WHERE hall = ? AND bin = ? ORDER BY rowid LIMIT 1",
                                (row["hall"], row["bin"])).fetchone()["shop"]
            made += conn.execute("INSERT OR IGNORE INTO rent VALUES (?, ?, ?, ?, ?, ?)",
                                 (ident, shop, row["hall"], row["bin"], week, cents)).rowcount
    log.info("rent charged week=%s bins=%d", week, made)
    return made
