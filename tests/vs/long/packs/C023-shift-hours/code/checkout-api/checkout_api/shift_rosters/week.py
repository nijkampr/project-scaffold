"""What is planned in a week, for the planners and for a carrier that asks."""
import datetime as dt


def overview(conn, first):
    """{driver: [(day, start, end)]} of the seven days from first, in the order of the days."""
    until = (dt.date.fromisoformat(first) + dt.timedelta(days=7)).isoformat()
    found = {}
    for row in conn.execute("SELECT * FROM rosters WHERE day >= ? AND day < ? ORDER BY driver, day, start", (first, until)):
        found.setdefault(row["driver"], []).append((row["day"], row["start"], row["end"]))
    return found


def print_week(conn, first, out):
    for driver, shifts in sorted(overview(conn, first).items()):
        out.write("%s %s\n" % (driver, ", ".join("%s %s-%s" % shift for shift in shifts)))
