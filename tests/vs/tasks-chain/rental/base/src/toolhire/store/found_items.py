"""Things customers leave behind in a case or on a trailer. They are kept for ninety days."""
from toolhire.errors import HireError
from toolhire.rules import checks, dates
from toolhire.store import audit, rentals

KEPT_DAYS = 90
OUTCOMES = ("collected", "given_away", "thrown_away")


def found(conn, rental_id, what, day):
    rentals.get(conn, rental_id)
    what = checks.name(what, "a found thing: what it is")
    new = conn.execute("INSERT INTO found_items (rental_id, date, what) VALUES (?, ?, ?)",
                       (rental_id, day.isoformat(), what)).lastrowid
    audit.record(conn, "found", new, "create", rental=rental_id)
    return new


def settle(conn, item_id, outcome, day):
    checks.one_of(outcome, OUTCOMES, "what happened to it")
    row = conn.execute("SELECT * FROM found_items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HireError("no found item %s" % item_id)
    if row["outcome"] is not None:
        raise HireError("item %s is dealt with already" % item_id)
    if outcome != "collected" and day < keep_until(row):
        raise HireError("item %s is kept until %s" % (item_id, keep_until(row).isoformat()))
    conn.execute("UPDATE found_items SET outcome = ?, settled = ? WHERE id = ?", (outcome, day.isoformat(), item_id))
    audit.record(conn, "found", item_id, "settle", outcome=outcome)


def keep_until(row):
    return dates.add_days(dates.parse(row["date"]), KEPT_DAYS)


def waiting(conn):
    return conn.execute("SELECT f.*, c.name AS customer_name FROM found_items f JOIN rentals r ON r.id = f.rental_id "
                        "JOIN customers c ON c.id = r.customer_id WHERE f.outcome IS NULL ORDER BY f.date, f.id").fetchall()
