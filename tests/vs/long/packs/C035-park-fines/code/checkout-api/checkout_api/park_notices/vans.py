"""What the handhelds and the desk say about the vans of the rounds."""
import logging

from checkout_api.park_notices import store

log = logging.getLogger("vans")


def message(conn, msg):
    """Takes one message about the van of a round. Returns the id of the line in `uses`, or None when there is none."""
    row = conn.execute("SELECT * FROM uses WHERE round = ? AND day = ? ORDER BY from_at DESC",
                       (msg["round"], msg["day"])).fetchone()
    kind = msg["kind"]
    if kind == "taken":
        if row is not None:
            return None
        ident = store.next_id(conn, "uses", "PU")
        conn.execute("INSERT INTO uses (id, round, day, plate, carrier, from_at) VALUES (?, ?, ?, ?, ?, ?)",
                     (ident, msg["round"], msg["day"], msg["plate"], msg["carrier"], msg["at"]))
        log.info("van taken use=%s round=%s plate=%s carrier=%s", ident, msg["round"], msg["plate"], msg["carrier"])
    elif row is None:
        return None
    elif kind == "left":
        ident = row["id"]
        conn.execute("UPDATE uses SET left_at = ? WHERE id = ?", (msg["at"], ident))
        log.info("van left use=%s round=%s", ident, msg["round"])
    elif kind == "changed":
        ident = store.next_id(conn, "uses", "PU")
        conn.execute("INSERT INTO uses (id, round, day, plate, carrier, from_at) VALUES (?, ?, ?, ?, ?, ?)",
                     (ident, msg["round"], msg["day"], msg["plate"], row["carrier"], msg["at"]))
        log.info("van changed use=%s round=%s from=%s to=%s", ident, msg["round"], row["plate"], msg["plate"])
    else:
        ident = row["id"]
        conn.execute("UPDATE uses SET to_at = ? WHERE id = ?", (msg["at"], ident))
        log.info("van returned use=%s round=%s", ident, msg["round"])
    conn.commit()
    return ident
