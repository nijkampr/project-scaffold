"""Cash in and out of the till, and the counts at closing time."""
from toolhire.errors import HireError
from toolhire.rules import cash, checks
from toolhire.store import audit


def last_close(conn):
    return conn.execute("SELECT * FROM till_closings ORDER BY id DESC LIMIT 1").fetchone()


def require_open(conn, day):
    closing = last_close(conn)
    if closing is not None and day.isoformat() <= closing["date"]:
        raise HireError("the till is closed up to %s" % closing["date"])


def enter(conn, kind, cents, day, note=""):
    checks.one_of(kind, cash.KINDS, "the kind of entry")
    require_open(conn, day)
    if kind == "correction":
        if not note.strip():
            raise HireError("a correction needs a note")
    else:
        checks.positive(cents, "the amount")
    new = conn.execute("INSERT INTO till_entries (date, kind, cents, note) VALUES (?, ?, ?, ?)",
                       (day.isoformat(), kind, cents, note)).lastrowid
    audit.record(conn, "till", new, "entry", kind=kind, amount=cents)
    return new


def since_close(conn):
    """The entries that no closing covers yet."""
    closing = last_close(conn)
    after = closing["date"] if closing is not None else ""
    return conn.execute("SELECT * FROM till_entries WHERE date > ? ORDER BY date, id", (after,)).fetchall()


def should_hold(conn, day):
    closing = last_close(conn)
    opening = closing["counted_cents"] if closing is not None else 0
    return cash.expected(opening, [(row["kind"], row["cents"]) for row in since_close(conn)
                                   if row["date"] <= day.isoformat()])


def close(conn, day, counted):
    """Returns the difference between the count and what the till should hold."""
    require_open(conn, day)
    checks.not_negative(counted, "a count")
    if any(row["date"] > day.isoformat() for row in since_close(conn)):
        raise HireError("there are entries after %s" % day.isoformat())
    expected = should_hold(conn, day)
    new = conn.execute("INSERT INTO till_closings (date, expected_cents, counted_cents) VALUES (?, ?, ?)",
                       (day.isoformat(), expected, counted)).lastrowid
    audit.record(conn, "till", new, "close", date=day.isoformat(), counted=counted, expected=expected)
    return counted - expected


def closings(conn, first, last):
    return conn.execute("SELECT * FROM till_closings WHERE date BETWEEN ? AND ? ORDER BY date",
                        (first.isoformat(), last.isoformat())).fetchall()
