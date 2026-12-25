"""The statement of a week, sent on the Monday after it."""
import datetime as dt
import logging

log = logging.getLogger("close")


def waiting(conn, monday):
    """The entries that go on the statements of this Monday."""
    return conn.execute("SELECT * FROM entries WHERE statement IS NULL AND day <= ? ORDER BY hall, id",
                        (monday,)).fetchall()


def run(conn, monday):
    """Makes and sends the statements. Returns their ids."""
    week = (dt.date.fromisoformat(monday) - dt.timedelta(days=7)).isoformat()
    found = {}
    for row in waiting(conn, monday):
        found.setdefault(row["hall"], []).append(row)
    made = []
    with conn:
        for hall, rows in sorted(found.items()):
            ident = "ST-%s-%s" % (hall, week.replace("-", ""))
            cents = sum(row["cents"] for row in rows)
            conn.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, hall, week, cents, monday))
            conn.executemany("UPDATE entries SET statement = ? WHERE id = ?", [(ident, row["id"]) for row in rows])
            log.info("statement sent statement=%s cents=%d", ident, cents)
            made.append(ident)
    return made
