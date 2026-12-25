"""The nightly run: the fee goes back for every delivery that was late."""
import datetime as dt
import logging

from settlement_worker.slot_late import drops, store

log = logging.getLogger("late")


def late(day, hour, arrived, grace):
    """Whether somebody came more than grace minutes after the hour ended."""
    end = dt.datetime.fromisoformat(day) + dt.timedelta(hours=hour + 1, minutes=grace)
    return arrived[:19] > end.isoformat()


def run(conn, day, grace):
    """Returns the ids of the credits it made."""
    made = []
    with conn:
        drops.take_in(conn)
        number = int(store.next_id(conn)[3:])
        rows = conn.execute("SELECT s.*, a.arrived FROM slots s JOIN arrivals a USING (booking) WHERE s.day < ? AND "
                            "s.booking NOT IN (SELECT booking FROM credits WHERE who = 'late') ORDER BY s.booking",
                            (day,)).fetchall()
        for row in rows:
            if not late(row["day"], row["hour"], row["arrived"], grace):
                continue
            ident = "SC-%d" % number
            number += 1
            conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, 'open', ?, NULL, 'late')",
                         (ident, row["booking"], row["order_no"], row["shop"], row["cents"], day))
            log.info("credit made credit=%s booking=%s order=%s cents=%d", ident, row["booking"], row["order_no"],
                     row["cents"])
            made.append(ident)
    return made
