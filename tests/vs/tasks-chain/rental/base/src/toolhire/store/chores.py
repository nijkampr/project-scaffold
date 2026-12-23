"""The list of things to do in the shop: sweep the yard, test the extinguishers, ring the landlord."""
from toolhire.errors import HireError
from toolhire.rules import checks, dates, recurring
from toolhire.store import audit, staff


def add(conn, text, due, every="once", staff_id=None):
    text = checks.name(text, "a chore: its text")
    checks.one_of(every, recurring.EVERY, "how often")
    if staff_id is not None:
        staff.get(conn, staff_id)
    new = conn.execute("INSERT INTO chores (text, due, every, staff_id) VALUES (?, ?, ?, ?)",
                       (text, due.isoformat(), every, staff_id)).lastrowid
    audit.record(conn, "chore", new, "create", due=due.isoformat(), every=every)
    return new


def get(conn, chore_id):
    row = conn.execute("SELECT * FROM chores WHERE id = ?", (chore_id,)).fetchone()
    if row is None:
        raise HireError("no chore %s" % chore_id)
    return row


def give(conn, chore_id, staff_id):
    get(conn, chore_id)
    person = staff.get(conn, staff_id)
    if not person["active"]:
        raise HireError("%s no longer works here" % person["name"])
    conn.execute("UPDATE chores SET staff_id = ? WHERE id = ?", (staff_id, chore_id))
    audit.record(conn, "chore", chore_id, "give", staff=staff_id)


def done(conn, chore_id, day):
    """A chore that comes back moves to its next time, counted from the day it was done."""
    chore = get(conn, chore_id)
    if chore["finished"] is not None:
        raise HireError("chore %s is finished" % chore_id)
    later = recurring.following(day, chore["every"])
    if later is None:
        conn.execute("UPDATE chores SET finished = ? WHERE id = ?", (day.isoformat(), chore_id))
    else:
        conn.execute("UPDATE chores SET due = ? WHERE id = ?", (later.isoformat(), chore_id))
    audit.record(conn, "chore", chore_id, "done", date=day.isoformat())
    return later


def stop(conn, chore_id, day):
    chore = get(conn, chore_id)
    if chore["finished"] is not None:
        raise HireError("chore %s is finished already" % chore_id)
    conn.execute("UPDATE chores SET finished = ? WHERE id = ?", (day.isoformat(), chore_id))
    audit.record(conn, "chore", chore_id, "stop", date=day.isoformat())


def open_on(conn, day, within=0):
    """(chore, name of who has it) of everything due up to `within` days after the day."""
    limit = dates.add_days(day, within).isoformat()
    return conn.execute("SELECT c.*, p.name AS name FROM chores c LEFT JOIN staff p ON p.id = c.staff_id "
                        "WHERE c.finished IS NULL AND c.due <= ? ORDER BY c.due, c.id", (limit,)).fetchall()
