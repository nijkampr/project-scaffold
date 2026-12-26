"""A proposal for each count that left a bin low."""
import logging

log = logging.getLogger("propose")


def next_id(conn):
    return "SO-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM proposals").fetchone()[0]


def run(conn, day):
    rows = conn.execute("SELECT l.*, s.full FROM lows l JOIN shelf s USING (hall, bin, sku) WHERE l.at < ? "
                        "AND l.line NOT IN (SELECT line FROM proposals) ORDER BY l.line", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            ident, pieces = next_id(conn), row["full"] - row["free"]
            conn.execute("INSERT INTO proposals VALUES (?, ?, ?, ?, ?, ?, 'open', ?)",
                         (ident, row["line"], row["hall"], row["bin"], row["sku"], pieces, day))
            log.info("proposal made proposal=%s hall=%s bin=%s sku=%s free=%d pieces=%d", ident, row["hall"], row["bin"],
                     row["sku"], row["free"], pieces)
            made.append(ident)
    log.info("propose finished made=%d", len(made))
    return made
