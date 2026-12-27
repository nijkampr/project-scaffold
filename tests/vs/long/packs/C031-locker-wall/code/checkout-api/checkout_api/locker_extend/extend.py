"""A longer time for one parcel."""
import datetime as dt
import logging

log = logging.getLogger("extend")


def number(conn, table, prefix):
    return "%s-%d" % (prefix, conn.execute(
        "SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM %s" % table).fetchone()[0])


def add(conn, parcel, hours, who, at):
    """Moves the end of a parcel so many hours on and tells its wall. Returns the id of the extension."""
    row = conn.execute("SELECT * FROM parcels WHERE id = ?", (parcel,)).fetchone()
    moment = dt.datetime.strptime(row["until"], "%Y-%m-%dT%H:%M:%SZ") + dt.timedelta(hours=hours)
    until = moment.strftime("%Y-%m-%dT%H:%M:%SZ")
    with conn:
        ident = number(conn, "extensions", "EX")
        conn.execute("UPDATE parcels SET until = ? WHERE id = ?", (until, parcel))
        conn.execute("INSERT INTO extensions VALUES (?, ?, ?, ?, ?)", (ident, parcel, until, who, at))
        push = number(conn, "pushes", "PX")
        conn.execute("INSERT INTO pushes VALUES (?, ?, ?, ?, ?)", (push, parcel, row["wall"], until, at))
    log.info("extended extension=%s parcel=%s wall=%s until=%s push=%s", ident, parcel, row["wall"], until, push)
    return ident
