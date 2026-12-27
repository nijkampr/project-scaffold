"""The nightly run: points for the clean orders of the days before."""
import logging

log = logging.getLogger("run")


def run(conn, scans, door, day, from_day):
    """from_day: the first day that counts. Returns how many points it gave."""
    reported = {row["order_no"] for row in door.execute("SELECT order_no FROM errors")}
    given = 0
    for tote in scans.execute("SELECT * FROM totes WHERE day >= ? AND day < ? ORDER BY order_no", (from_day, day)).fetchall():
        if tote["order_no"] in reported:
            continue
        for pick in scans.execute("SELECT line FROM picks WHERE order_no = ? ORDER BY line", (tote["order_no"],)).fetchall():
            given += conn.execute("INSERT OR IGNORE INTO points (order_no, line, picker, day) VALUES (?, ?, ?, ?)",
                                  (tote["order_no"], pick["line"], tote["picker"], tote["day"])).rowcount
    log.info("points given points=%d from=%s", given, from_day)
    conn.commit()
    return given
