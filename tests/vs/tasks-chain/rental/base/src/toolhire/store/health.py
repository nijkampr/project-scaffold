"""Looks over the database for things that should not be there. It reports; it changes nothing."""
from toolhire.store import parts, rentals


def twice_out(conn):
    rows = conn.execute("SELECT t.code, COUNT(*) AS n FROM rentals r JOIN tools t ON t.id = r.tool_id "
                        "WHERE r.return_date IS NULL GROUP BY t.id HAVING COUNT(*) > 1 ORDER BY t.code")
    return ["tool %s is out %d times at once" % (row["code"], row["n"]) for row in rows]


def backwards(conn):
    rows = conn.execute("SELECT id FROM rentals WHERE due_date < out_date OR "
                        "(return_date IS NOT NULL AND return_date < out_date) ORDER BY id")
    return ["rental %d ends before it starts" % row["id"] for row in rows]


def overpaid(conn):
    found = []
    for row in conn.execute("SELECT id FROM rentals WHERE return_date IS NULL ORDER BY id"):
        left = rentals.owed(conn, row["id"])
        if left < 0:
            found.append("rental %d is paid more than it costs" % row["id"])
    return found


def shelves(conn):
    return ["part %s: less than none on the shelf" % part["code"] for part in parts.listing(conn)
            if parts.on_hand(conn, part["id"]) < 0]


def orphans(conn):
    return ["foreign key broken in %s, row %s" % (row[0], row[1]) for row in conn.execute("PRAGMA foreign_key_check")]


def problems(conn):
    found = []
    for check in (twice_out, backwards, overpaid, shelves, orphans):
        found.extend(check(conn))
    return found
