"""The evening run: each notice that came in gets the round that had the van."""
import logging

log = logging.getLogger("match")


def had(conn, plate, at):
    """The line of `uses` for the van at that moment, or None."""
    return conn.execute("SELECT * FROM uses WHERE plate = ? AND from_at <= ? AND (to_at IS NULL OR to_at >= ?) "
                        "ORDER BY from_at DESC", (plate, at, at)).fetchone()


def run(conn, day):
    """Matches the notices that came in that day. Returns their ids."""
    rows = conn.execute("SELECT * FROM notices WHERE matched_on IS NULL AND came_on = ? ORDER BY id", (day,)).fetchall()
    for row in rows:
        use = had(conn, row["plate"], row["at"])
        conn.execute("UPDATE notices SET use_id = ?, carrier = ?, matched_on = ? WHERE id = ?",
                     (use["id"] if use else "", use["carrier"] if use else "", day, row["id"]))
        log.info("notice matched notice=%s plate=%s at=%s use=%s carrier=%s", row["id"], row["plate"], row["at"],
                 use["id"] if use else "none", use["carrier"] if use else "none")
    conn.commit()
    return [row["id"] for row in rows]
