"""The night run: the lease of a day for every van that was out."""
import logging

log = logging.getLogger("lease")


def run(conn, day):
    """Books the lease of the days before. Returns the ids."""
    made = []
    rows = conn.execute("SELECT d.plate, d.day, v.carrier, v.day_cents FROM days d JOIN vans v USING (plate) "
                        "WHERE d.day < ? AND v.carrier != '' AND NOT EXISTS (SELECT 1 FROM entries e WHERE e.plate = d.plate "
                        "AND e.day = d.day) ORDER BY d.day, d.plate", (day,)).fetchall()
    number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) FROM entries").fetchone()[0]
    for row in rows:
        number += 1
        ident = "PL-%d" % number
        conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?)",
                     (ident, row["carrier"], row["plate"], row["day"], row["day_cents"]))
        log.info("lease booked entry=%s plate=%s account=%s cents=%d", ident, row["plate"], row["carrier"], row["day_cents"])
        made.append(ident)
    conn.commit()
    return made
