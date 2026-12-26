"""The nightly run: the arrivals the way the late credits keep them, and a fine for each late one."""
import datetime as dt
import logging

log = logging.getLogger("fines")
GRACE = 15


def take_in(conn):
    for row in conn.execute("SELECT * FROM inbox ORDER BY seq").fetchall():
        conn.execute("INSERT OR IGNORE INTO arrivals VALUES (?, ?, ?)", (row["booking"], row["arrived"], row["msg"]))
    conn.execute("DELETE FROM inbox")


def late(day, hour, arrived):
    end = dt.datetime.fromisoformat(day) + dt.timedelta(hours=hour + 1, minutes=GRACE)
    return arrived[:19] > end.isoformat()


def run(conn, day, cents):
    """cents: the fine, 0 while carriers are not fined. Returns how many fines it made."""
    made = 0
    with conn:
        take_in(conn)
        if cents:
            rows = conn.execute("SELECT r.*, a.arrived FROM rounds r JOIN arrivals a USING (booking) WHERE r.day < ? AND "
                                "r.booking NOT IN (SELECT booking FROM fines) ORDER BY r.booking", (day,)).fetchall()
            for row in rows:
                if late(row["day"], row["hour"], row["arrived"]):
                    conn.execute("INSERT INTO fines VALUES (?, ?, ?, ?)", (row["booking"], row["carrier"], cents, day))
                    made += 1
    log.info("run finished day=%s fines=%d cents_each=%d", day, made, cents)
    return made
