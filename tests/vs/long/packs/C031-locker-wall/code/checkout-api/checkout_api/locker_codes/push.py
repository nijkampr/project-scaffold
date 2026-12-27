"""What a wall is told about a parcel: until when its code works."""
import logging

log = logging.getLogger("push")


def next_id(conn):
    return "PS-%d" % conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM pushes").fetchone()[0]


def send(conn, parcel, at):
    """Tells the wall of a parcel until when its code works. parcel: its row. Returns the id of the push."""
    ident = next_id(conn)
    conn.execute("INSERT INTO pushes VALUES (?, ?, ?, ?, ?)", (ident, parcel["id"], parcel["wall"], parcel["until"], at))
    log.info("push sent push=%s parcel=%s wall=%s until=%s", ident, parcel["id"], parcel["wall"], parcel["until"])
    return ident
