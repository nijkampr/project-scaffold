"""The nightly run: waiting time beyond the free minutes, a line for each round."""
import logging

log = logging.getLogger("pay")


def minutes_of(conn, round_id):
    """How long the van of a round waited, by its report."""
    row = conn.execute("SELECT minutes FROM waits WHERE round = ?", (round_id,)).fetchone()
    return row["minutes"] if row else None


def next_id(conn):
    return "WL-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM lines").fetchone()[0]


def run(conn, day, free_minutes, minute_cents):
    """Returns the ids of the lines it made."""
    rows = conn.execute("SELECT r.id, v.carrier FROM rounds r JOIN vans v ON v.van = r.van WHERE r.day < ? AND r.id NOT IN "
                        "(SELECT round FROM lines) ORDER BY r.day, r.id", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            minutes = minutes_of(conn, row["id"])
            if minutes is None or minutes <= free_minutes:
                continue
            ident = next_id(conn)
            conn.execute("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?)", (
                ident, row["id"], row["carrier"], minutes, (minutes - free_minutes) * minute_cents, day))
            log.info("wait line=%s round=%s carrier=%s minutes=%d", ident, row["id"], row["carrier"], minutes)
            made.append(ident)
    return made
