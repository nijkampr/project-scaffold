"""The nightly run: what was delivered and given goes into the pay report, and a report is made after its period."""
import datetime as dt
import logging

from ledger_service.staff_payroll import store

log = logging.getLogger("book")
AFTER = 4  # days after the end of a period on which its report is made


def _add(conn, ref, part, kind, staff, period, cents, day):
    ident = store.next_id(conn)
    conn.execute("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 (ident, ref, part, kind, staff, period, period, cents, day))
    log.info("booked item=%s ref=%s part=%d staff=%s period=%s cents=%d", ident, ref, part, staff, period, cents)


def _seen(conn, ref, part):
    return conn.execute("SELECT 1 FROM items WHERE ref = ? AND part = ?", (ref, part)).fetchone() is not None


def book(conn, room, day):
    """The credits and give-backs of the discount room that have no item yet."""
    credits = room.execute("SELECT id, staff, period, cents, 1 AS part FROM credits WHERE day < ? ORDER BY id", (day,)).fetchall()
    for row in credits:
        if _seen(conn, row["id"], row["part"]):
            continue
        _add(conn, row["id"], row["part"], "discount", row["staff"], row["period"], row["cents"], day)
    for row in room.execute("SELECT g.return_id, g.staff, g.cents, c.period FROM givebacks g JOIN credits c "
                            "ON c.order_no = g.order_no AND c.corrects IS NULL ORDER BY g.return_id").fetchall():
        if _seen(conn, row["return_id"], 0):
            continue
        _add(conn, row["return_id"], 0, "giveback", row["staff"], row["period"], -row["cents"], day)


def report(conn, room, day):
    """The reports of the periods that are over long enough. Returns how many rows it made."""
    made = 0
    for period in room.execute("SELECT * FROM periods ORDER BY first_day").fetchall():
        due = dt.date.fromisoformat(period["last_day"]) + dt.timedelta(days=AFTER)
        if day < due.isoformat() or conn.execute("SELECT 1 FROM reports WHERE period = ?", (period["id"],)).fetchone():
            continue
        for row in conn.execute("SELECT staff, SUM(cents) AS cents FROM items WHERE in_period = ? GROUP BY staff ORDER BY staff",
                                (period["id"],)).fetchall():
            conn.execute("INSERT INTO reports VALUES (?, ?, ?, ?)", (period["id"], row["staff"], row["cents"], day))
            made += 1
        log.info("report made period=%s rows=%d", period["id"], made)
    return made


def run(conn, room, day):
    with conn:
        book(conn, room, day)
        return report(conn, room, day)
