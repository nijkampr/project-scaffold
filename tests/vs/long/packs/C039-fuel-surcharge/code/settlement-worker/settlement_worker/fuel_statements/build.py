"""The statements of a Monday, one for each carrier that drove in the week before."""
import datetime as dt
import logging

log = logging.getLogger("build")


def total(conn, table, carrier, week, day):
    """The cents of the rows of a table that are of that carrier and week and on no statement yet."""
    return conn.execute("SELECT COALESCE(SUM(cents), 0) FROM %s WHERE carrier = ? AND day >= ? AND day < ? "
                        "AND statement IS NULL" % table, (carrier, week, day)).fetchone()[0]


def cap_of(conn, carrier):
    """The most a carrier is sent for a week, or None."""
    row = conn.execute("SELECT cap_cents FROM caps WHERE carrier = ?", (carrier,)).fetchone()
    return row["cap_cents"] if row else None


def build(conn, day):
    """On a Monday: a statement about the week before. Returns the ids. Any other day there is nothing to make."""
    date = dt.date.fromisoformat(day)
    if date.weekday() != 0:
        return []
    week, made = (date - dt.timedelta(days=7)).isoformat(), []
    with conn:
        carriers = [row[0] for row in conn.execute(
            "SELECT DISTINCT carrier FROM lines WHERE statement IS NULL AND day >= ? AND day < ? ORDER BY carrier", (week, day))]
        for carrier in carriers:
            ident = "FS-%s-%s" % (carrier, week.replace("-", ""))
            if conn.execute("SELECT 1 FROM statements WHERE id = ?", (ident,)).fetchone():
                continue
            rounds = total(conn, "lines", carrier, week, day)
            cap = cap_of(conn, carrier)
            cents = rounds if cap is None else min(rounds, cap)
            conn.execute("INSERT INTO statements (id, carrier, week, rounds_cents, cents, made_on, state) "
                         "VALUES (?, ?, ?, ?, ?, ?, 'open')", (ident, carrier, week, rounds, cents, day))
            conn.execute("UPDATE lines SET statement = ? WHERE carrier = ? AND day >= ? AND day < ? AND statement IS NULL",
                         (ident, carrier, week, day))
            log.info("statement made statement=%s carrier=%s rounds_cents=%d cents=%d", ident, carrier, rounds, cents)
            made.append(ident)
    return made
